# FinOpsBench-v2

FinQA-grounded agentic environments. Each FinQA question is re-instantiated as a self-contained tool-use environment: the agent sees only a scenario description and tool signatures (never the source table) and must reach the answer through multi-hop tool calls.

## Per-example layout (`finqa_agents/agent_*/`)

| File | Role |
|---|---|
| `agent_system_prompt.txt` | Scenario + question + tool descriptions (no table data, no answer hints) |
| `initial_solution.txt` / `.py` | Gold answer and the direct solution it was derived from (Stage 1) |
| `synthetic_db_generator.py` / `_augmented.py` | Scripts that create the SQLite backing stores (Stages 2, 5) |
| `synthetic_env*.db`, `synthetic_finance.db` | Generated backing stores |
| `tools.py` / `tools_augmented.py` | Basic and augmented tool sets: core tools, partial-information tools, distractor tools (Stages 3, 6) |
| `tool_proxy.py` | Same tools wrapped for `smolagents` (`TOOLS` list) |
| `correct_plan*.py` / `.txt` | Executable reference solutions over basic / augmented tools (Stages 4, 7) |
| `agent.py`, `test_agent.py` | Per-example runnable agent and its smoke test (Stage 9) |

The directories include intermediate build files on purpose: every pipeline stage is execution-validated, and keeping the intermediates makes each example auditable end-to-end. The paper's 1,108-example benchmark is the subset of directories whose full pipeline (all 9 stages) validated successfully.

## Evaluation

```bash
python run_eval_grounded.py --model gpt-4.1 --output my_run --runner SA
python compare_outputs.py --output my_run
```

Runners (`agent_runners/`): `SA.py` — smolagents `ToolCallingAgent` (native tool calling, `max_steps=10`); `LI_native.py` — LlamaIndex `FunctionAgent`; `LI_react.py` — LlamaIndex ReAct. All accept `--api_base`/`--api_key`, so any OpenAI-compatible endpoint (vLLM, DeepSeek, proxies) works without code changes.

Scoring (`compare_outputs.py`): the last number in the agent's answer is compared against `initial_solution.txt` with a tolerance of one least significant digit (percent/comma normalisation included); yes/no answers are compared as booleans.

## Construction pipeline (`pipeline/`)

`create_dataset_v3.py` drives the 9-stage generation described in the paper (Section 4.2): initial solution → backing store → basic tools → correct plan → augmented store → augmented tools → augmented plan → system prompt → agent code. Every stage's output is executed; on failure the stage is retried with the error message in context (up to 10 attempts). All prompts live in `pipeline/prompts.py` (see also `../PROMPTS.md`). Requires a checkout of [FinQA](https://github.com/czyssrs/FinQA) (`FINQA_ROOT`).
