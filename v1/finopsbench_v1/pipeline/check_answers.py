import asyncio
from llama_index.llms.openai import OpenAI
from llama_index.core.prompts import RichPromptTemplate
from llama_index.core.llms import LLM
from pydantic import Field
import tqdm

from finopsbench_v1.core import retry, get_config, parallel_process_and_write, BaseConfig
from finopsbench_v1.types import DatasetItem, Verdict


PROMPT = RichPromptTemplate("""# Task
You are a financial expert specializing in answering question and writing reports.
You have a user's query and two answers. The first answer is definitely correct.
Judge whether the second answer is correct or not.

# Data

## User query
{{query}}

## Anwer 1
{{expected_output}}

## Answer 2
{{agent_dialog[agent_dialog | length - 1].content}}

# Output format
Write your reasoning and the final verdict  YES/NO in JSON format like this:
```json
{
  "reasoning": "...",
  "is_correct": true | false
}
```
""")


@retry
async def check_correct_answer(item: DatasetItem, llm: LLM) -> Verdict:
    result = await llm.astructured_predict(Verdict, PROMPT, **item.model_dump(exclude_none=True))
    return result


class Config(BaseConfig):
    model: str = Field("o4-mini", description="Model to use")


async def main():
    config, done_queries = get_config("10_check_correct_answer", "09_judgements.jsonl", "10_check_correct_answer.jsonl", config_class=Config)
    llm = OpenAI(model=config.model)

    items_to_process = []
    with config.input_path.open() as f_in:
        for line in f_in:
            item = DatasetItem.model_validate_json(line)
            if item.query in done_queries:
                continue
            items_to_process.append(item)

    async def process(item: DatasetItem) -> DatasetItem:
        if not item.passed_judgement:
            return item
        try:
            with config.instr.start_span(name="check-correct-answer") as span:
                span.tag_with_query(item.query)
                verdict = await check_correct_answer(item, llm)
            item.output_matches_expected = verdict
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Error processing item {item.query}: {e}")
            item.data_error = str(e)
            return item
        return item

    good = 0
    progress = tqdm.tqdm(total=len(items_to_process))
    def report_progress(item: DatasetItem):
        nonlocal good
        if item.output_matches_expected and item.output_matches_expected.is_correct:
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