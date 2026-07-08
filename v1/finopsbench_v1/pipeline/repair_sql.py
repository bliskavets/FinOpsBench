import asyncio
from typing import List

import sqlite3
from llama_index.core.llms import LLM
from llama_index.core.prompts import RichPromptTemplate
from llama_index.llms.openai import OpenAI
import tqdm

from finopsbench_v1.types import DatasetItem
from finopsbench_v1.core import get_config, parallel_process_and_write


FIX_SQL_PROMPT = RichPromptTemplate("""You are a financial analysis SQL expert. You are given a SQL query that is not correct.
You need to fix the SQL query to be correct.

{% if schema %}
# Schema
{{schema}}
{% endif %}

# SQL query
{{sql}}

# Error
{{error}}

# Output format

Write the fixed SQL query and nothing else.
""")


def end_of_statement(line: str) -> bool:
    no_comment = line.split("--")[0].strip()
    return no_comment.endswith(";")

def ensure_end_of_statement(line: str) -> str:
    if end_of_statement(line):
        return line
    parts = line.split("--")
    out = parts[0].strip() + ";"
    if len(parts) > 1:
        out += " -- " + "--".join(parts[1:])
    return out

def split_into_statements(sql: str) -> List[str]:
    out_st = []
    curst = []
    for line in sql.split("\n"):
        curst.append(line)
        if end_of_statement(line):
            out_st.append("\n".join(curst))
            curst = []
    if curst:
        out_st.append("\n".join(curst))
    return out_st

async def make_sql_correct(pre_sql: str, sql: str, llm: LLM) -> str:
    for _ in range(5):
        conn = sqlite3.connect(":memory:")
        if pre_sql:
            conn.executescript(pre_sql)
        parts = split_into_statements(sql)
        error = None
        bad_i = None
        for i, part in enumerate(parts):
            if part.strip():
                try:
                    conn.executescript(part)
                    conn.commit()
                except Exception as e:
                    error = str(e)
                    bad_i = i
                    break
        conn.close()
        if error is None:
            break
        print(f"Error found in:\n{part}\nError: {error}")

        fixed_sql = await llm.apredict(FIX_SQL_PROMPT, schema=pre_sql,sql=parts[bad_i], error=error)
        fixed_sql = ensure_end_of_statement(fixed_sql)

        print(f"Fixed SQL:\n{fixed_sql}")
        print("-" * 80)
        print()
        new_parts = parts[:bad_i] + [fixed_sql] + parts[bad_i+1:]
        sql = "\n".join(new_parts)

    if error is not None:
        return None

    return sql


async def run_task(task: DatasetItem, llm: LLM) -> DatasetItem:
    """Execute the SQL and fix if it's broken."""
    sql = await make_sql_correct("", task.schema_sql, llm)
    if sql is None:
        return task
    task.schema_sql = sql

    sql = await make_sql_correct(task.schema_sql, task.data_sql, llm)
    if sql is None:
        return task
    task.data_sql = sql
    task.data_error = None
    return task


async def main():
    config, done_queries = get_config("04_ensure_correct_sql", "03_data.jsonl", "04_data_with_correct_sql.jsonl")
    llm = OpenAI(model="o4-mini")  ## Ignoring the model from config

    # Read all items to process
    items_to_process = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query not in done_queries:
                items_to_process.append(item)

    print(f"Processing {len(items_to_process)} items with 8 parallel workers")

    # Define processing function with instrumentation
    async def process(item: DatasetItem) -> DatasetItem:
        with config.instr.start_span(name="ensure-correct-sql") as span:
            span.tag_with_query(item.query)
            return await run_task(item, llm)

    total = 0
    good = 0
    progress = tqdm.tqdm(total=len(items_to_process))
    def report_progress(item: DatasetItem):
        nonlocal total, good
        total += 1
        if item.data_error is None:
            good += 1
        progress.update(1)
        progress.set_postfix(good=good, total=total)

    # Process in parallel and write results immediately
    with config.output_path.open("a") as f_out:
        await parallel_process_and_write(
            items_to_process,
            process,
            f_out,
            on_complete=report_progress,
        )


if __name__ == "__main__":
    asyncio.run(main())