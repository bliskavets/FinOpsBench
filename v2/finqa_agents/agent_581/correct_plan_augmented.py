import argparse
from pathlib import Path

from tools_augmented import (
    list_available_report_types,
    get_report_id,
    get_metric_by_report,
    calculate_ratio,
    format_percentage,
)

"""
correct_plan_augmented.py
-------------------------
This script follows the *intended multi-hop path* through the **augmented**
set of tools to answer the question:

    "What is the net income margin for 2015?"

Reasoning chain (explicit):
1. Discover which report variants exist for the year 2015.
2. Select the "proforma" variant – only this aligns with the scenario’s
   markdown table.
3. Retrieve the `report_id` for that (year, report_type) pair.
4. Pull `net_sales` and `net_earnings` metrics tied to the report.
5. Compute the margin = earnings / sales.
6. Convert to a percentage string with one decimal place.

Every step relies exclusively on the public tool interfaces exposed in
`tools_augmented.py`; no direct SQL, no hidden constants.
"""

TARGET_YEAR = 2015
DESIRED_REPORT_TYPE = "proforma"  # The ground-truth variant embedded by the DB generator


def derive_net_income_margin(year: int) -> str:
    """End-to-end derivation using only public tools."""

    # Step 1: discover report types ------------------------------------------------
    available_types = list_available_report_types(year)
    if DESIRED_REPORT_TYPE not in available_types:
        raise RuntimeError(
            f"'{DESIRED_REPORT_TYPE}' report not present for year {year}. Available: {available_types}"
        )

    # Step 2: obtain report_id ------------------------------------------------------
    report_id = get_report_id(year, DESIRED_REPORT_TYPE)

    # Step 3: pull the two necessary metrics ---------------------------------------
    net_sales = get_metric_by_report(report_id, "net_sales")
    net_earnings = get_metric_by_report(report_id, "net_earnings")

    # Step 4: compute and format the margin ----------------------------------------
    margin_raw = calculate_ratio(net_earnings, net_sales)
    return format_percentage(margin_raw, decimals=1)  # Expected → "7.8%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2015 net income margin via augmented tool chain."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = derive_net_income_margin(TARGET_YEAR)
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
