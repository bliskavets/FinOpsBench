import asyncio
from tqdm import tqdm
from llama_index.llms.openai import OpenAI
from llama_index.core.prompts import RichPromptTemplate
import tqdm

from finopsbench_v1.types import DatasetItem
from finopsbench_v1.core import retry, get_config, parallel_process_and_write


PROMPT = RichPromptTemplate("""<task>
You are a QA expert working on AI agents in finances. You are given a query asked to that agent and a database schema that should be queried.
Create the data that should be stored in this database that:
- is sufficient to answer the query
- is looking natural
- contains some distractor data that can guide the agent in a wrong direction

Also, create the expected answer to that query given the created data.
Today's date is 2025-07-24.
</task>

<query>
{{query}}
</query>

<database_schema>
{{schema}}
</database_schema>

<output_format_description>
# Reasoning
... your reasoning ...

# Data
```sql
... a single SQL code block that inserts the data into all the tables
```

# Expected output
... a concise expected answer to the question ...
</output_format_description>
""")

@retry()
async def make_data(llm, query: str, schema: str) -> str:
    resp = await llm.apredict(PROMPT, query=query, schema=schema)

    reasoning, rest = resp.split("```sql", 1)
    data, rest = rest.strip().split("```", 1)
    _, expected_output = rest.strip().split("# Expected output", 1)
    return reasoning.strip(), data.strip(), expected_output.strip()


async def main():
    config, done_queries = get_config("03_make_data", "02_db_schemas.jsonl", "03_data.jsonl")
    llm = OpenAI(model=config.model, temperature=1, max_tokens=10000)
    items = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items.append(item)

    async def process(item: DatasetItem) -> DatasetItem:
        try:
            with config.instr.start_span(name="make-data") as span:
                span.tag_with_query(item.query)
                reasoning, data, expected_output = await make_data(llm, item.query, item.schema_sql)
                item.data_reasoning = reasoning
                item.data_sql = data
                item.expected_output = expected_output
        except Exception as e:
            print(f"Error processing item {item.query}: {e}")
            item.data_error = str(e)
            return item
        return item

    good = 0
    progress = tqdm.tqdm(total=len(items))
    def report_progress(item: DatasetItem):
        nonlocal good
        if item.data_reasoning is not None and item.data_sql is not None and item.expected_output is not None:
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