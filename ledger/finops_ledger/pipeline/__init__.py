"""FinOpsBench Ledger construction pipeline.

Stage order (paper Section 4.1):
 1. expand_queries       -- seed query expansion + near-duplicate filtering
 2. generate_schemas     -- per-query database schema generation
 3. generate_data        -- backing data generation (incl. distractor rows)
 4. repair_sql           -- execution-based SQL validation and repair
 5. generate_traces      -- reference agent trace generation
 6. judge                -- panel judgement (3 LLM judges x 5 criteria)
 7. reconcile_feedback   -- aggregate judge criticism into actionable feedback
 8. apply_feedback       -- re-run the agent with feedback (improvement loop)
 9. judge (second pass)  -- re-judge improved examples
    check_answers        -- final filtering: answer-consistency check

Run the full pipeline with ``run_pipeline.sh``; intermediate artifacts keep
their numbered file names (``01_queries.jsonl`` ... ``09_judgements.jsonl``)
so that the funnel in the paper can be recomputed from any run directory.
"""
