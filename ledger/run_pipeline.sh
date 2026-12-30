#!/bin/bash
# End-to-end FinOpsBench Ledger construction pipeline.
# Intermediate artifacts keep numbered names (01_queries.jsonl ... 09_judgements.jsonl)
# so the construction funnel can be recomputed from any run directory.

export exp_name=expand-10k-try

python -m finops_ledger.pipeline.expand_queries --seeds seed-queries.jsonl
python -m finops_ledger.pipeline.generate_schemas
python -m finops_ledger.pipeline.generate_data
python -m finops_ledger.pipeline.repair_sql
python -m finops_ledger.pipeline.generate_traces

# First judgement + improvement pass
python -m finops_ledger.pipeline.judge
python -m finops_ledger.pipeline.reconcile_feedback
python -m finops_ledger.pipeline.apply_feedback

# Second judgement pass
python -m finops_ledger.pipeline.judge --override_stage_name 09_judge_agents_2 --input_fname 08_incorporated_feedback.jsonl --output_fname 09_judgements.jsonl

# Filter final dataset and report its size
jq -c 'select(.passed_judgement == true)' < exp/${exp_name}/09_judgements.jsonl > exp/${exp_name}/final_dataset.jsonl
FINAL_SIZE=$(wc -l < exp/${exp_name}/final_dataset.jsonl)
echo "Final dataset size: $FINAL_SIZE"
