import argparse
import os

# Import the augmented tool set (multi-hop path)
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_financial_fact,
    subtract_numbers,
    round_to_decimals,
)

"""correct_plan_augmented.py
This file codifies the *ideal* multi-step reasoning chain that an agent
should replicate with the augmented tool set.  Steps:
    1. Resolve the company name to its internal ID.
    2. Resolve the metric name ("net_revenue") to its internal ID.
    3. Retrieve the 2016 value (millions USD).
    4. Retrieve the 2015 value (millions USD).
    5. Subtract to obtain the year-over-year change.
    6. Round to one decimal place.
The final result is written to the path supplied via --output.
"""

COMPANY_NAME = "Entergy New Orleans, Inc."
METRIC_NAME = "net_revenue"
YEAR_PREV = 2015
YEAR_CURR = 2016


def main():
    parser = argparse.ArgumentParser(
        description="Compute net change in net revenue for Entergy New Orleans, Inc. using augmented tool set."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ---- Step 1: look-up IDs via helper tools ----
    company_id = get_company_id(COMPANY_NAME)
    metric_id = get_metric_id(METRIC_NAME)

    # ---- Step 2: fetch financial facts ----
    revenue_curr = get_financial_fact(company_id, YEAR_CURR, metric_id)
    revenue_prev = get_financial_fact(company_id, YEAR_PREV, metric_id)

    # ---- Step 3: compute difference & round ----
    diff = subtract_numbers(revenue_curr, revenue_prev)
    net_change = round_to_decimals(diff, 1)  # keep one decimal place

    answer = str(net_change)

    # Ensure directory exists & write out answer
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
