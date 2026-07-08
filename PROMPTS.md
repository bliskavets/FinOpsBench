# Prompt Index

Every prompt used to construct and evaluate FinOpsBench, with its exact location in this repository.

## FinOpsBench-v1 construction (9-stage pipeline)

| Stage | Prompt | Location |
|---|---|---|
| 1. Query generation (seed expansion) | `PROMPT` | `v1/finopsbench_v1/pipeline/expand_queries.py` |
| 2. Schema generation | prompt template | `v1/finopsbench_v1/pipeline/generate_schemas.py` |
| 3. Data generation (incl. distractors + expected answer) | `<task>` prompt | `v1/finopsbench_v1/pipeline/generate_data.py` |
| 4. Execution-based SQL validation & repair | `FIX_SQL_PROMPT` | `v1/finopsbench_v1/pipeline/repair_sql.py` |
| 5. Reference agent trace — agent system prompt | `SYSTEM_TEMPLATE` | `v1/finopsbench_v1/pipeline/generate_traces.py` |
| 6/9. Panel judgement (3 judges × 5 criteria) | `PROMPT` | `v1/finopsbench_v1/pipeline/judge.py` |
| 7. Feedback reconciliation | `PROMPT` | `v1/finopsbench_v1/pipeline/reconcile_feedback.py` |
| 8. Feedback application | `INCORPORATE_FEEDBACK_PROMPT` | `v1/finopsbench_v1/pipeline/apply_feedback.py` |
| Final filtering: answer-consistency check | `PROMPT` | `v1/finopsbench_v1/pipeline/check_answers.py` |

Panel judgement criteria (`v1/finopsbench_v1/types.py`): `data_is_natural`, `trace_is_reasonable`, `trace_is_sound`, `reasoning_is_grounded`, `answer_is_sound`; an example passes only with 2/3 judge approval on **all** criteria.

Judge models (as used for the released dataset): Claude Sonnet 4, o4-mini, o3-mini — one per panel seat (`v1/finopsbench_v1/pipeline/judge.py`). Default generator model: GPT-4.1-mini; stages 4/7/8 use o4-mini.

## FinOpsBench-v1 evaluation

| Purpose | Prompt | Location |
|---|---|---|
| Agent system prompt (evaluation) | `RUN_AGENT_SYSTEM_PROMPT` | `v1/finopsbench_v1/evaluation/run_eval.py` |
| LLM-judge answer grading (agent answer vs reference) | `EVALUATE_RESULT_PROMPT` | `v1/finopsbench_v1/evaluation/run_eval.py` |

## FinOpsBench-v2 construction (9-stage pipeline)

| Purpose | Prompt | Location |
|---|---|---|
| Full 9-stage environment generator (all stages described; per-stage instruction + all previous stage files in context) | `prompt_template` | `v2/pipeline/prompts.py` |
| Execution-error repair loop | `error_fixation_prompt_template` | `v2/pipeline/prompts.py` |

Stage 8 of this pipeline produces each example's `agent_system_prompt.txt`; Stage 9 produces the per-example `agent.py`. Generator model: o3 (`v2/pipeline/create_dataset_v3.py`).
