import asyncio
from llama_index.llms.openai import OpenAI
from llama_index.llms.anthropic import Anthropic
from llama_index.core.prompts import RichPromptTemplate
from llama_index.core.llms import LLM
from llama_index.core.prompts import RichPromptTemplate
import tqdm

from finopsbench_v1.core import retry, get_config, parallel_process_and_write
from finopsbench_v1.types import DatasetItem, Judgement, majority_passes

PROMPT = RichPromptTemplate("""# Task
You are a senior QA engineer working on AI agents for finance. You have to judge the test case provided and check the following rules:

- The test case's data should be natural: it should be similar to what data could a real company have, and how it would be stored in a database.
- The agent's trace should be reasonable: the agent should looks at the data needed to answer the query.
- The agent's trace should be sound: the reasoning steps should be logical, should follow from the previous steps and lead to the final answer.
- The agent's reasoning and final answer should be grounded: the only data the agent has access to is what was returned from its tool calls. The reasoning should not be based on any other data, including the data in the database that was not queries with the tools.
- The agent's final answer should answer the users's query.

In case one of these requirements are not met, you should provide a concise actionable feedback to the author can improve the test case.
Today's date is 2025-07-24.

# Test case:

## Query
{{ item.query }}

## SQL schema
{{ item.schema_sql }}

## Data
{{ item.data_sql }}

## Agent trace
{{ item.agent_dialog | tojson(2) }}

# Output format
Reply with JSON object like this:
{
   "data_is_natural": 1 | 0,
   "trace_is_reasonable": 1 | 0,
   "trace_is_sound": 1 | 0,
   "reasoning_is_grounded": 1 | 0,
   "answer_is_sound": 1 | 0,
   "feedback": "... concise and actionable ..."
}
""")


@retry
async def judge_item(item: DatasetItem, llm: LLM) -> Judgement:
    result = await llm.astructured_predict(Judgement, PROMPT, item=item.model_dump(exclude_none=True))
    result.model = llm.model
    return result


async def main():
    config, done_queries = get_config("06_judge_agents", "05_agent_traces.jsonl", "06_judgements.jsonl")

    llms = [
        Anthropic(model="claude-sonnet-4-0"),
        OpenAI(model="o4-mini"),
        OpenAI(model="o3-mini"),
    ]

    items_to_process = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items_to_process.append(item)

    async def process(item: DatasetItem) -> DatasetItem:
        if item.data_error or item.passed_judgement is not None:
            return item
        judgements = []
        with config.instr.start_span(name="judge-agents") as span:
            span.tag_with_query(item.query)
            try:
                judgements = await asyncio.gather(*[judge_item(item, llm) for llm in llms])
            except Exception as e:
                print(f"Error: {e}")
                item.data_error = str(e)
                return item
        item.judgements = judgements
        item.passed_judgement = majority_passes(judgements)
        return item

    total_items = 0
    good = 0
    progress = tqdm.tqdm(total=len(items_to_process))

    def report_progress(item: DatasetItem):
        nonlocal total_items, good
        total_items += 1
        if item.passed_judgement:
            good += 1
        progress.update(1)
        progress.set_postfix(good=good, total=total_items)

    with config.output_path.open("a") as f_out:
        await parallel_process_and_write(
            items=items_to_process,
            process_fn=process,
            output_file=f_out,
            on_complete=report_progress,
        )


if __name__ == "__main__":
    asyncio.run(main())