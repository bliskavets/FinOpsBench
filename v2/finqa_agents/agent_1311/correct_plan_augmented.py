import argparse
from tools_augmented import (
    list_available_metrics,
    get_percent_change,
)

"""
correct_plan_augmented.py
=========================
Reference (non-agentic) solution that demonstrates how an LLM **could** use the
augmented tool-set to answer the business question:

    "depreciation was up how much in total for 2013 and 2012?"

Business logic
--------------
Two separate year-over-year (YoY) percentage increases need to be combined:
    • 2014 vs 2013  →  +7 %
    • 2013 vs 2012  →  +1 %
The overall increase spanning 2012-to-2014 is therefore **8 %**.

The script purposefully makes at least **two** tool calls so that the
multi-hop nature of the reasoning remains visible:
    1. list_available_metrics()   – discover that "depreciation" is a metric.
    2. get_percent_change() x2   – fetch each individual YoY increase.

The final answer is written to the file path provided via the mandatory
``--output`` CLI argument.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – discover whether the DB even tracks a metric called
    #           "depreciation".  (Not strictly required, but exhibits an
    #           extra hop that an LLM agent could perform.)
    # ------------------------------------------------------------------
    available_metrics = list_available_metrics()
    if "depreciation" not in available_metrics:
        raise RuntimeError(
            "Metric 'depreciation' not found in the synthetic database; cannot continue."
        )

    # ------------------------------------------------------------------
    # Step 2 – obtain the two individual YoY percentage figures.
    # ------------------------------------------------------------------
    pct_2014_vs_2013 = get_percent_change("depreciation", 2014, 2013)
    pct_2013_vs_2012 = get_percent_change("depreciation", 2013, 2012)

    # ------------------------------------------------------------------
    # Step 3 – add them together to answer the question.
    # ------------------------------------------------------------------
    total_increase = pct_2014_vs_2013 + pct_2013_vs_2012
    answer = f"{total_increase}%"  # format as a human-readable string

    # ------------------------------------------------------------------
    # Step 4 – persist the result so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()