# Prompt Index

Every prompt used to construct and evaluate FinOpsBench, with its exact location in this repository.

## Ledger construction (9-stage pipeline)

| Stage | Prompt | Location |
|---|---|---|
| 1. Query generation (seed expansion) | `PROMPT` | `ledger/finops_ledger/pipeline/expand_queries.py` |
| 2. Schema generation | prompt template | `ledger/finops_ledger/pipeline/generate_schemas.py` |
| 3. Data generation (incl. distractors + expected answer) | `<task>` prompt | `ledger/finops_ledger/pipeline/generate_data.py` |
| 4. Execution-based SQL validation & repair | `FIX_SQL_PROMPT` | `ledger/finops_ledger/pipeline/repair_sql.py` |
| 5. Reference agent trace — agent system prompt | `SYSTEM_TEMPLATE` | `ledger/finops_ledger/pipeline/generate_traces.py` |
| 6/9. Panel judgement (3 judges × 5 criteria) | `PROMPT` | `ledger/finops_ledger/pipeline/judge.py` |
| 7. Feedback reconciliation | `PROMPT` | `ledger/finops_ledger/pipeline/reconcile_feedback.py` |
| 8. Feedback application | `INCORPORATE_FEEDBACK_PROMPT` | `ledger/finops_ledger/pipeline/apply_feedback.py` |
| Final filtering: answer-consistency check | `PROMPT` | `ledger/finops_ledger/pipeline/check_answers.py` |

Panel judgement criteria (`ledger/finops_ledger/types.py`): `data_is_natural`, `trace_is_reasonable`, `trace_is_sound`, `reasoning_is_grounded`, `answer_is_sound`; an example passes only with 2/3 judge approval on **all** criteria.

Judge models (as used for the released dataset): Claude Sonnet 4, o4-mini, o3-mini — one per panel seat (`ledger/finops_ledger/pipeline/judge.py`). Default generator model: GPT-4.1-mini; stages 4/7/8 use o4-mini.

## Ledger evaluation

| Purpose | Prompt | Location |
|---|---|---|
| Agent system prompt (evaluation) | `RUN_AGENT_SYSTEM_PROMPT` | `ledger/finops_ledger/evaluation/run_eval.py` |
| LLM-judge answer grading (agent answer vs reference) | `EVALUATE_RESULT_PROMPT` | `ledger/finops_ledger/evaluation/run_eval.py` |

## Filings construction (9-stage pipeline)

| Purpose | Prompt | Location |
|---|---|---|
| Full 9-stage environment generator (all stages described; per-stage instruction + all previous stage files in context) | `prompt_template` | `filings/pipeline/prompts.py` |
| Execution-error repair loop | `error_fixation_prompt_template` | `filings/pipeline/prompts.py` |

Stage 8 of this pipeline produces each example's `agent_system_prompt.txt`; Stage 9 produces the per-example `agent.py`. Generator model: o3 (`filings/pipeline/create_dataset.py`).

The released prompts and tool descriptions do not show the reference answer as a format example: `filings/pipeline/mask_examples.py` masks such examples.
