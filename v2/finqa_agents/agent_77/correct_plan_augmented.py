import argparse
from tools_augmented import (
    lookup_quarter_id,
    translate_metric_name_to_code,
    get_metric_value,
    compute_percentage,
)

"""
correct_plan_augmented.py
-------------------------
This script demonstrates the *ideal* sequence of tool calls that an agent has to
execute in order to answer the question:

    "For the year ended December 31 2013, what was the net margin for the 2nd
    quarter?"

Net margin = Operating Income  /  Sales & Service Revenues

The plan intentionally makes use of every core tool that must be chained by the
agent:
    1. lookup_quarter_id   – map (year, quarter) ➜ surrogate key
    2. translate_metric_name_to_code – map human label ➜ metric_code
    3. get_metric_value    – fetch the raw numbers
    4. compute_percentage  – derive the percentage string

The final answer should be the string "6.9%".
"""

def main():
    parser = argparse.ArgumentParser(
        description="Execute the canonical tool-call sequence to obtain the answer."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: identify the surrogate key for 2013 Q2
    # ------------------------------------------------------------------
    quarter_id = lookup_quarter_id(year=2013, quarter=2)

    # ------------------------------------------------------------------
    # Step-2: translate human-readable metric names to metric_codes
    # ------------------------------------------------------------------
    op_inc_code = translate_metric_name_to_code("Operating Income")
    sales_rev_code = translate_metric_name_to_code("Sales and Service Revenues")

    # ------------------------------------------------------------------
    # Step-3: fetch the raw numeric values for the chosen quarter
    # ------------------------------------------------------------------
    operating_income = get_metric_value(op_inc_code, quarter_id)
    sales_revenue = get_metric_value(sales_rev_code, quarter_id)

    # ------------------------------------------------------------------
    # Step-4: compute net margin as a percentage string rounded to one decimal
    # ------------------------------------------------------------------
    net_margin_pct = compute_percentage(operating_income, sales_revenue, decimals=1)

    # Persist the answer so the evaluation harness can consume it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(net_margin_pct)


if __name__ == "__main__":
    main()