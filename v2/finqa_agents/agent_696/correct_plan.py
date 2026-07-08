import argparse, os
from tools import get_financial_metric_value, subtract_numbers

"""correct_plan.py
This script shows the *ideal reasoning chain* that an agent should eventually
re-discover by using the available tools.
Steps:
1. Look-up Entergy New Orleans, Inc. net revenue for 2016 (millions USD).
2. Look-up the same metric for 2015.
3. Subtract 2015 value from 2016 value to obtain the year-over-year change.
4. Round the result to one decimal place (because the source numbers have one).
"""

COMPANY_NAME = "Entergy New Orleans, Inc."
METRIC = "net_revenue"
YEAR_OLD = 2015
YEAR_NEW = 2016


def main():
    parser = argparse.ArgumentParser(description="Compute net change in net revenue for Entergy New Orleans, Inc. (2016 vs 2015)")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # --- Tool calls (the same sequence the agent is expected to follow) ---
    revenue_new = get_financial_metric_value(COMPANY_NAME, YEAR_NEW, METRIC)
    revenue_old = get_financial_metric_value(COMPANY_NAME, YEAR_OLD, METRIC)

    raw_change = subtract_numbers(revenue_new, revenue_old)
    net_change = round(raw_change, 1)  # keep one decimal as in disclosure

    answer = str(net_change)

    # ensure output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
