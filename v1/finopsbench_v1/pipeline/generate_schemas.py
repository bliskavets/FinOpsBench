import asyncio
import tqdm
from llama_index.llms.openai import OpenAI
from llama_index.core.prompts import RichPromptTemplate

from finopsbench_v1.core import get_config, retry, parallel_process_and_write
from finopsbench_v1.types import DatasetItem


PROMPT = RichPromptTemplate("""# Task
You are a QA expert working on AI agents in finances. You are given a query asked to that agent.
You job is to create a database schema that is

- Plausible for a real company
- Sufficient for answering that query
- Succinct

# Input query
{{query}}

# Output format
Output your reasoning followed by a single Markdown-fenced SQL block that contains SQL statements for creating the database. Optimize for sqlite3
""")


@retry()
async def make_db_schema(llm, query: str) -> tuple[str, str]:
    resp = await llm.apredict(PROMPT, query=query)

    reasoning, rest = resp.split("```sql", 1)
    sql = rest.strip().split("```")[0].strip()
    return reasoning, sql


async def main():
    config, done_queries = get_config("02_make_db_schemas", "01_queries.jsonl", "02_db_schemas.jsonl")
    items = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items.append(item)

    llm = OpenAI(model=config.model, temperature=1, max_tokens=10000)

    async def process(item: DatasetItem) -> DatasetItem:
        try:
            with config.instr.start_span(name="make-db-schema") as span:
                span.tag_with_query(item.query)
                reasoning, sql = await make_db_schema(llm, item.query)
                item.schema_reasoning = reasoning
                item.schema_sql = sql
            return item
        except Exception as e:
            print(f"Error processing item {item.query}: {e}")
            item.data_error = str(e)
            return item

    good = 0
    progress = tqdm.tqdm(total=len(items))
    def report_progress(item: DatasetItem):
        nonlocal good
        if item.schema_reasoning is not None and item.schema_sql is not None:
            good += 1
        progress.update(1)
        progress.set_postfix(good=good)

    with config.output_path.open("a") as f_out:
        await parallel_process_and_write(
            items=items,
            process_fn=process,
            output_file=f_out,
            on_complete=report_progress,
        )

if __name__ == "__main__":
    asyncio.run(main())