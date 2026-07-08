import argparse
from pathlib import Path

from tools_augmented import (
    get_segment_metric_value,
)

"""
correct_plan_augmented.py
-------------------------
Implements – step-by-step – the *same* reasoning as in the baseline
`correct_plan.py`, but relies exclusively on the richer helper functions that
operate on the **augmented** synthetic database (via `tools_augmented.py`).

The question we must answer is:

    If HR Solutions generated 25 % of total revenues, what were total revenues
    for Aon in 2010 (in millions)?

Required chain of reasoning
===========================
1. Retrieve the 2010 revenue (in USD m) for the «HR Solutions» segment – this is
   stored in the DB under the metric name "revenue_m".
2. Retrieve the segment’s share of consolidated revenue – metric "share_pct".
3. Compute consolidated revenue as:

        consolidated = revenue_m / (share_pct / 100)

4. Format the answer with a single decimal place (to match the reference
   8 444.0) and write it to the path provided via `--output`.
"""

SEGMENT_NAME = "HR Solutions"
YEAR = 2010

REVENUE_METRIC = "revenue_m"
SHARE_METRIC = "share_pct"


# --------------------------------------------------------------------------- #
# Main execution flow                                                         #
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # --- Step 1: fetch segment revenue ------------------------------------ #
    revenue_m = get_segment_metric_value(YEAR, SEGMENT_NAME, REVENUE_METRIC)
    if revenue_m is None:
        raise RuntimeError(
            f"Could not locate metric '{REVENUE_METRIC}' for segment '{SEGMENT_NAME}' in {YEAR}."
        )

    # --- Step 2: fetch segment share percentage --------------------------- #
    share_pct = get_segment_metric_value(YEAR, SEGMENT_NAME, SHARE_METRIC)
    if share_pct is None:
        raise RuntimeError(
            f"Could not locate metric '{SHARE_METRIC}' for segment '{SEGMENT_NAME}' in {YEAR}."
        )

    # --- Step 3: compute consolidated revenue ----------------------------- #
    total_revenue = revenue_m / (share_pct / 100.0)

    # We round to one decimal place to mirror the reference solution.
    answer_str = f"{total_revenue:.1f}"

    # --- Write out --------------------------------------------------------- #
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
