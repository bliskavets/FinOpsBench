import asyncio
import sqlite3
from typing import Optional, List

from llama_index.core.agent import ReActAgent, AgentInput, AgentOutput
from pydantic import BaseModel, Field
from llama_index.core.prompts import RichPromptTemplate
from llama_index.core.tools import FunctionTool
from llama_index.core.base.llms.types import MessageRole, ChatMessage, ChatResponse, TextBlock
import tqdm
from workflows import Context

from finopsbench_v1.core import retry, get_config, parallel_process_and_write, BaseConfig
from finopsbench_v1.providers import make_llm
from finopsbench_v1.types import DatasetItem, Message
from finopsbench_v1 import db as db_ops

class Evaluation(BaseModel):
    agent_dialog: List[Message]
    model: str | None = None
    judge_model: str | None = None
    correct: bool | None = None
    reasoning: str | None = None


class EvaluatedDatasetItem(DatasetItem):
    evaluation: Optional[Evaluation] = None


class Config(BaseConfig):
    eval_model: str = Field("gpt-4.1", description="Model to evaluate")
    judge_model: str = Field("o4-mini", description="Model to use as a judge")
    local_model: bool = Field(False, description="Use local model")
    api_base: str | None = Field(None, description="OpenAI-compatible endpoint for the eval model (overrides provider routing)")
    remove_think: bool = Field(True, description="Remove <think>...</think> from output")
    use_react: bool = Field(False, description="Use ReAct agent")
    max_rounds: int = Field(6, description="Maximum number of rounds to run the agent")


RUN_AGENT_SYSTEM_PROMPT = RichPromptTemplate(
"""You are a financial analysis assistant.
You have access to a tool called `execute_sql` that can run SQL queries against the company database.
Use it whenever you need raw data to answer the user's question.
The database schema is the following:

{{schema_sql}}
""")

def make_sql_tool(conn: sqlite3.Connection) -> FunctionTool:
    def execute_sql(query: str) -> dict:
        """Execute a SQL query against the company financial database and return the results as JSON.
        Args:
            query: A valid SQL query to run.
        Returns:
            The results of the SQL query as JSON.
        """
        try:
            return db_ops.execute_sql(conn, query)
        except Exception as e:
            raise Exception(f"Error executing SQL query: {e}")
    return FunctionTool.from_defaults(execute_sql)


async def run_with_native_tool_calling(task: DatasetItem, tools: List[FunctionTool], llm, config: Config) -> List[ChatMessage]:
    history = [
        ChatMessage(
            role=MessageRole.SYSTEM,
            content=RUN_AGENT_SYSTEM_PROMPT.format(**task.model_dump()),
        )
    ]

    done = False
    history.append(
        ChatMessage(
            role=MessageRole.USER,
            content=task.query,
        ))
    for _ in range(config.max_rounds):
        response = await llm.achat_with_tools(
            tools=tools,
            chat_history=history,
            allow_parallel_tool_calls=True,
        )
        if config.remove_think:
            for i,block in enumerate(response.message.blocks):
                if isinstance(block, TextBlock):
                    response.message.blocks[i] = TextBlock(text=block.text.split("</think>")[-1])
        history.append(response.message)

        tool_calls = llm.get_tool_calls_from_response(response, error_on_no_tool_call=False)
        if len(tool_calls) == 0:
            done = True
            break
        for tool_call in tool_calls:
            if tool_call.tool_name == "execute_sql":
                tool = tools[0]
                tool_result = tool.call(**tool_call.tool_kwargs)
                history.append(
                    ChatMessage(
                        role=MessageRole.TOOL,
                        content=str(tool_result),
                        additional_kwargs={"tool_call_id": tool_call.tool_id},
                    ))
    if not done:
        raise Exception("Max rounds reached")
    return history


async def run_with_react(task: DatasetItem, tools: List[FunctionTool], llm, config: Config) -> List[ChatMessage]:
    agent = ReActAgent(
        llm=llm,
        tools=tools,
        timeout=240,
        max_iterations=config.max_rounds,
        streaming=False,
    )
    ctx = Context(agent)

    task_prompt = RUN_AGENT_SYSTEM_PROMPT.format(**task.model_dump())
    task_prompt = task_prompt + "\n\n# Query\n" + task.query

    handler = agent.run(task_prompt, ctx=ctx)

    history = []
    async for event in handler.stream_events():
        if isinstance(event, AgentInput):
            history = event.input
        elif isinstance(event, AgentOutput):
            history.append(event.response)
    return history


@retry()
async def run_agent(task: DatasetItem, config: Config) -> Evaluation | None:
    """Execute the full pipeline and return the conversation."""
    conn = None
    try:
        conn = db_ops.create_in_memory_db(task.schema_sql, task.data_sql)
    except Exception as e:
        task.data_error = str(e)
        return None

    llm = make_llm(
        config.eval_model,
        local=config.local_model,
        api_base=config.api_base,
        max_tokens=10240,
    )
    tools = [make_sql_tool(conn)]

    try:
        if config.use_react:
            history = await run_with_react(task, tools, llm, config)
        else:
            history = await run_with_native_tool_calling(task, tools, llm, config)
    finally:
        conn.close()

    def llama_index_message_to_pydantic(m: ChatMessage) -> Message:
        tool_calls = llm.get_tool_calls_from_response(ChatResponse(message=m), error_on_no_tool_call=False)
        return Message(
            role=m.role,
            content=m.content,
            tool_calls=[t.model_dump() for t in tool_calls],
            tool_call_id=m.additional_kwargs.get("tool_call_id", None),
        )

    agent_dialog = [llama_index_message_to_pydantic(m) for m in history]
    return Evaluation(agent_dialog=agent_dialog, model=config.eval_model)


EVALUATE_RESULT_PROMPT = RichPromptTemplate(
"""You are a financial analysis expert. You need to check if the agent's answer is correct.
You are given a query, the correct answer, and the agent's answer.
You need to evaluate the agent's answer and report if it is correct or not.

# Query
{{query}}

# Correct answer
{{expected_output}}

# Agent's answer
{{agent_answer}}

# Output format
```json
{
    "reasoning": "... your reasoning here ...",
    "correct": true | false,
}
```
"""
)


class EvaluationOutput(BaseModel):
    reasoning: str
    correct: bool


@retry()
async def evaluate_result(task: DatasetItem, evaluation: Evaluation, model: str = "o4-mini") -> Evaluation:
    llm = make_llm(model)
    correct_answer = task.agent_dialog[-1].content
    agent_answer = evaluation.agent_dialog[-1].content
    evaluation_result = await llm.astructured_predict(EvaluationOutput, EVALUATE_RESULT_PROMPT, query=task.query, expected_output=correct_answer, agent_answer=agent_answer)
    evaluation.reasoning = evaluation_result.reasoning
    evaluation.correct = evaluation_result.correct
    evaluation.judge_model = model
    return evaluation


async def main():
    config, done_queries = get_config("eval_model", "eval_sample.jsonl", "eval_sample_evaluated.jsonl", Config)


    items_to_process = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = EvaluatedDatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items_to_process.append(item)

    async def process(item: EvaluatedDatasetItem) -> EvaluatedDatasetItem:
        if item.output_matches_expected is not None and not item.output_matches_expected.is_correct:
            return item
        try:
            with config.instr.start_span(name="evaluate-result") as span:
                span.tag_with_query(item.query)
                evaluation = await run_agent(item, config)
                if evaluation is None:
                    return item
                evaluation = await evaluate_result(item, evaluation, model=config.judge_model)
            item.evaluation = evaluation
        except Exception as e:
            print(f"Error processing item {item.query}: {e}")
            item.data_error = str(e)
            return item
        return item

    good = 0
    progress = tqdm.tqdm(total=len(items_to_process))
    def report_progress(item: DatasetItem):
        nonlocal good
        if item.evaluation and item.evaluation.correct:
            good += 1
        progress.update(1)
        progress.set_postfix(good=good)

    with config.output_path.open("a") as f_out:
        await parallel_process_and_write(
            items=items_to_process,
            process_fn=process,
            output_file=f_out,
            on_complete=report_progress,
        )

if __name__ == "__main__":
    asyncio.run(main())