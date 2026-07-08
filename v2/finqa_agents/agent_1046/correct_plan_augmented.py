import argparse

from tools_augmented import (
    list_available_metrics,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
)


# ---------------------------------------------------------------------------
# Correct plan for the *augmented* environment
# ---------------------------------------------------------------------------
# Objective:  "What is the increase observed in the weighted average grant date
#              fair value of the restricted stocks in 2006 and 2007?"
#
# High-level strategy (multi-hop):
#   1) Discover which metrics are available for "Humana Inc." so that an agent
#      realises the exact spelling of the metric it needs (this is technically
#      optional for us as humans, but we include it to showcase the multi-hop
#      trajectory expected from an autonomous model).
#   2) Fetch the *weighted_avg_grant_date_fair_value* metric for both 2006 and
#      2007 via `get_metric_value`.
#   3) Compute the percentage change with `calculate_percentage_change`.
#   4) Format the final answer with two decimal places using `format_percentage`.
# ---------------------------------------------------------------------------

COMPANY_NAME = "Humana Inc."
TARGET_METRIC = "weighted_avg_grant_date_fair_value"
YEAR_OLD = 2006
YEAR_NEW = 2007


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage increase in Humana's weighted-average grant-date fair value between 2006 and 2007 using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="File to write the resulting answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Optional discovery step – verify that the desired metric exists
    # ------------------------------------------------------------------
    available_metrics = list_available_metrics(COMPANY_NAME)
    if TARGET_METRIC not in available_metrics:
        raise RuntimeError(f"Metric '{TARGET_METRIC}' not found for company '{COMPANY_NAME}'.")

    # ------------------------------------------------------------------
    # 2. Retrieve the metric values for the two years of interest
    # ------------------------------------------------------------------
    value_2006 = get_metric_value(COMPANY_NAME, TARGET_METRIC, YEAR_OLD)
    value_2007 = get_metric_value(COMPANY_NAME, TARGET_METRIC, YEAR_NEW)

    if value_2006 is None or value_2007 is None:
        raise RuntimeError("Missing metric observations for one or both years.")

    # ------------------------------------------------------------------
    # 3. Compute the percentage increase 2006 → 2007
    # ------------------------------------------------------------------
    pct_increase = calculate_percentage_change(value_2006, value_2007)

    # ------------------------------------------------------------------
    # 4. Format the result exactly as required
    # ------------------------------------------------------------------
    answer_str = format_percentage(pct_increase, decimals=2)

    # ------------------------------------------------------------------
    # 5. Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
