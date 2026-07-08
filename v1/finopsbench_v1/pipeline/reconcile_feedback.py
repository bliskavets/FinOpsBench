import asyncio
from llama_index.llms.openai import OpenAI
from llama_index.core.prompts import RichPromptTemplate
from llama_index.core.llms import LLM
import tqdm

from finopsbench_v1.core import retry, get_config, parallel_process_and_write
from finopsbench_v1.types import DatasetItem


PROMPT = RichPromptTemplate("""# Task
You are an expert financial analyst and QA architect. Your are working on a test for a financial AI agent, and the test case
is not correct. You need to read expert's feedback and reconcile the feedback into a signle item of feedback that is
- concise
- actionable
- if implemented, should completely fix the test case

Note that the database engine is sqlite.

# Test case components
## Query
{{query}}

## Data
{{schema_sql}}

{{data_sql}}

{% if agent_dialog[0] %}
## Agent trace
{{ agent_dialog | tojson(2) }}
{% endif  %}

# Feedback
{% if data_error %}
# SQL execution error
{{ data_error }}

{% endif %}
{% if judgements %}
{% for j in judgements %}
## Expert's feedback
{{j.feedback}}

{% endfor %}
{% endif %}

# Output format

Write the consolidated feedback and nothing else.
""")


@retry
async def reconcile_feedback(item: DatasetItem, llm: LLM) -> str:
    result = await llm.apredict(PROMPT, **item.model_dump(exclude_none=True))
    return result


async def main():
    config, done_queries = get_config("07_reconcile_feedback", "06_judgements.jsonl", "07_reconciled_feedback.jsonl")
    llm = OpenAI(model="o4-mini")  # Ignoring the model from config

    items_to_process = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items_to_process.append(item)

    async def process(item: DatasetItem) -> DatasetItem:
        if item.passed_judgement != False:
            return item
        try:
            with config.instr.start_span(name="reconcile-feedback") as span:
                span.tag_with_query(item.query)
                feedback = await reconcile_feedback(item, llm)
            item.reconciled_feedback = feedback
        except Exception as e:
            print(f"Error processing item {item.query}: {e}")
            item.data_error = str(e)
            return item
        return item

    good = 0
    progress = tqdm.tqdm(total=len(items_to_process))
    def report_progress(item: DatasetItem):
        nonlocal good
        if item.reconciled_feedback or item.passed_judgement:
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