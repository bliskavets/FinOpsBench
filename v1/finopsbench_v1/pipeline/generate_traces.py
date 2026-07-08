import asyncio
import sqlite3

from llama_index.llms.openai import OpenAI
from llama_index.core.prompts import RichPromptTemplate
from llama_index.core.tools import FunctionTool
from llama_index.core.base.llms.types import MessageRole, ChatMessage, ChatResponse
import tqdm

from finopsbench_v1 import db as db_ops
from finopsbench_v1.core import retry, get_config, parallel_process_and_write
from finopsbench_v1.types import DatasetItem, Message

SYSTEM_TEMPLATE = RichPromptTemplate("""
You are a financial analysis assistant for the {{user_role}}.
You have access to a tool called `execute_sql` that can run SQL queries against the company database.
Use it whenever you need raw data to answer the user's question.
Today's date is 2025-07-24.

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

@retry()
async def run_task(llm, task: DatasetItem, *, max_rounds: int = 6) -> DatasetItem:
    """Execute the full pipeline and return the conversation."""
    conn = None
    try:
        conn = db_ops.create_in_memory_db(task.schema_sql, task.data_sql)
    except Exception as e:
        task.data_error = str(e)
        return task

    tools = [make_sql_tool(conn)]

    history = [
            ChatMessage(
                role=MessageRole.SYSTEM,
                content=SYSTEM_TEMPLATE.format(**task.model_dump()),
            ),
            ChatMessage(
                role=MessageRole.USER,
                content=task.query,
            ),
    ]

    try:
        done = False
        for _ in range(max_rounds):
            response = await llm.achat_with_tools(
                tools=tools,
                chat_history=history,
                allow_parallel_tool_calls=True,
            )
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

    finally:
        conn.close()

    if not done:
        raise Exception("Max rounds reached")

    def llama_index_message_to_pydantic(m: ChatMessage) -> Message:
        tool_calls = llm.get_tool_calls_from_response(ChatResponse(message=m), error_on_no_tool_call=False)
        return Message(
            role=m.role,
            content=m.content,
            tool_calls=[t.model_dump() for t in tool_calls],
            tool_call_id=m.additional_kwargs.get("tool_call_id", None),
        )

    # Convert to Pydantic Message list
    task.agent_dialog = [llama_index_message_to_pydantic(m) for m in history]
    return task


async def main():
    config, done_queries = get_config("05_sql_task_agent", "04_data_with_correct_sql.jsonl", "05_agent_traces.jsonl")
    llm = OpenAI(model=config.model)

    items_to_process = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items_to_process.append(item)

    async def process(item: DatasetItem) -> DatasetItem:
        try:
            with config.instr.start_span(name="sql-task-agent") as span:
                span.tag_with_query(item.query)
                return await run_task(llm, item)
        except Exception as e:
            print(f"Error: {e}")
            item.data_error = str(e)
            return item

    errors = 0
    progress = tqdm.tqdm(total=len(items_to_process))
    def report_progress(item: DatasetItem):
        nonlocal errors
        if item.data_error:
            errors += 1
        progress.update(1)
        progress.set_postfix(errors=errors)

    with config.output_path.open("a") as f_out:
        await parallel_process_and_write(
            items=items_to_process,
            process_fn=process,
            output_file=f_out,
            on_complete=report_progress,
        )

if __name__ == "__main__":
    asyncio.run(main())