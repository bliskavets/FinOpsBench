# FinOpsBench

Official implementation and data release for the paper:

**FinOpsBench: A Benchmark for Evaluating Agentic LLMs on Financial Analysis Tasks with Tool Use**

FinOpsBench evaluates LLM agents that must answer financial-analysis questions by **retrieving all information through tool calls** — nothing needed for the answer is present in the prompt. It is released in two complementary versions:

| | FinOpsBench-v1 | FinOpsBench-v2 |
|---|---|---|
| Examples | 5,979 (synthetic) | 1,108 (FinQA-grounded) |
| Tool surface | Single structured-data (SQL) tool | Many custom Python tools + distractor tools |
| Backing store | Per-example SQLite DB, freshly generated | Per-example SQLite DB reconstructed from FinQA tables |
| Quality control | Panel of 3 LLM judges (5 criteria, majority vote) | Execution-based validation at every stage |
| Ground truth | Expected answer + reference agent trace | Executable reference plan (`correct_plan_augmented.py`) |

## Repository layout

```
v1/                     FinOpsBench-v1: construction pipeline + evaluation
  finopsbench_v1/
    types.py            Data model (DatasetItem, Judgement, panel-vote logic)
    db.py               SQLite helpers (in-memory stores, query execution)
    core.py             Config, retries, parallel processing, tracing
    providers.py        LLM provider routing (OpenAI / OpenRouter / Anthropic / local)
    pipeline/           Construction stages 1-9 + final filtering:
                        expand_queries, generate_schemas, generate_data,
                        repair_sql, generate_traces, judge, reconcile_feedback,
                        apply_feedback, check_answers
    evaluation/         run_eval (agent rollout + LLM-judge grading),
                        compare_runs (Streamlit, McNemar test), statistics
  run_pipeline.sh       End-to-end pipeline driver
  seed-queries.jsonl    The 12 seed queries
  data/finopsbench_v1_pool.jsonl.gz   Post-panel example pool (8,233 items)

v2/                     FinOpsBench-v2: FinQA-grounded agentic environments
  pipeline/             9-stage environment generator (create_dataset_v3.py, prompts.py, ...)
  finqa_agents/         Per-example environment directories (see v2/README.md)
  agent_runners/        Evaluation runners: SA.py (smolagents), LI_native.py, LI_react.py
  run_eval_grounded.py  Evaluation orchestrator (runs a model over all environments)
  compare_outputs.py    Numeric answer comparison / accuracy computation
  results/              Sample per-model evaluation outputs

tests/                  Unit tests (offline; run with `pytest`)
PROMPTS.md              Index of every prompt used in both construction pipelines
```

## Quickstart

Dependencies are managed with [uv](https://docs.astral.sh/uv/):

```bash
uv sync && . .venv/bin/activate
export OPENAI_API_KEY=...      # agents + judges
export ANTHROPIC_API_KEY=...   # one of the three v1 panel judges
./mlflow.sh &                  # tracing backend expected at localhost:7777
```

### Evaluate a model on v1

```bash
cd v1
gunzip -k data/finopsbench_v1_pool.jsonl.gz
python -m finopsbench_v1.evaluation.run_eval --exp_name my_run --eval_model gpt-4.1 [--use_react] [--local_model]
```

Model names are routed automatically (`finopsbench_v1/providers.py`): plain names go to the OpenAI API, `claude-*` to Anthropic, `openrouter/<vendor>/<model>` through [OpenRouter](https://openrouter.ai) (`OPENROUTER_API_KEY`), `--local_model` to an OpenAI-compatible server on `localhost:8000` (e.g. vLLM), and `--api_base` to any custom OpenAI-compatible endpoint. Grading is done by an LLM judge (`--judge_model`, default `o4-mini`) comparing the agent's final answer with the reference answer.

### Evaluate a model on v2

```bash
cd v2
python run_eval_grounded.py --model gpt-4.1 --output my_run --runner SA        # smolagents, native tool calling
python run_eval_grounded.py --model openrouter/qwen/qwen3-30b-a3b --output my_run --runner SA   # via OpenRouter
python run_eval_grounded.py --model <id> --output my_run --runner LI_react \
    --api_base http://localhost:8000/v1 --api_key ...                          # any OpenAI-compatible endpoint
python compare_outputs.py --output my_run                                      # accuracy
```

Each `finqa_agents/agent_*/` directory is a self-contained environment: system prompt, tools, distractor tools, SQLite backing store, and an executable reference plan.

### Rebuild the benchmark from scratch

- **v1**: `cd v1 && ./run_pipeline.sh` (stages 1–9 + filtering; see `PROMPTS.md` for every prompt).
- **v2**: `cd v2/pipeline && python create_dataset_v3.py` with `FINQA_ROOT` pointing at a [FinQA](https://github.com/czyssrs/FinQA) checkout.

## Tests

```bash
pytest tests/
```

The suite is fully offline (data model, panel-vote logic, SQLite helpers, provider routing, answer comparison).

## License

Released under the MIT License. FinOpsBench-v2 is a derivative work of [FinQA](https://github.com/czyssrs/FinQA) (MIT License); we redistribute only derivative artifacts, not the original FinQA tables.
