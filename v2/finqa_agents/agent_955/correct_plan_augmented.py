import argparse
from tools_augmented import (
    list_companies,
    get_industry_segment_operating_profit,
    calculate_percentage_change,
    format_percentage,
)

"""
correct_plan_augmented.py
-------------------------
Derive the answer to the question using ONLY the public tools from
`tools_augmented.py` (which itself relies on the augmented synthetic DB).

High-level recipe
=================
1.  Discover (or assert) that the company of interest – “International Paper” –
    is present in the database by scanning the list of companies returned by
    the `list_companies()` tool.  This step is not strictly necessary for the
    hard-coded solution, but demonstrates how an *agent* could first orient
    itself among several entities.
2.  Fetch the metric “industry segment operating profits” for 2004 and 2005
    via the dedicated helper `get_industry_segment_operating_profit()`.
3.  Compute the percentage change from 2004 (old) to 2005 (new) with
    `calculate_percentage_change()`.
4.  Round to the nearest integer and append a percent symbol using
    `format_percentage()`.
"""

COMPANY_NAME = "International Paper"
METRIC_YEARS = (2004, 2005)


def main() -> str:
    # ---------------------------------------------------------------------
    # 1. Confirm the company exists (defensive programming / illustrative).
    # ---------------------------------------------------------------------
    if COMPANY_NAME not in list_companies():
        raise RuntimeError(f"Required company '{COMPANY_NAME}' not found in DB.")

    # ---------------------------------------------------------------------
    # 2. Retrieve the two numeric values needed for the calculation.
    # ---------------------------------------------------------------------
    value_2004 = get_industry_segment_operating_profit(COMPANY_NAME, METRIC_YEARS[0])
    value_2005 = get_industry_segment_operating_profit(COMPANY_NAME, METRIC_YEARS[1])

    # ---------------------------------------------------------------------
    # 3. Compute percentage change (2004 → 2005).
    # ---------------------------------------------------------------------
    pct_change = calculate_percentage_change(new_value=value_2005, old_value=value_2004)

    # ---------------------------------------------------------------------
    # 4. Format as a human-readable, rounded string (e.g. "-5%").
    # ---------------------------------------------------------------------
    answer = format_percentage(pct_change)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written."
    )
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
