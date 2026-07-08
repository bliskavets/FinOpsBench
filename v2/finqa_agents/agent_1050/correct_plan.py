#!/usr/bin/env python3
"""
correct_plan.py

Uses the high-level tools defined in tools.py to reproduce the
percentage asked in the question:

    "What percentage of specialty businesses sales were due to chemicals
    sales in 2005?"

The required reasoning chain is:
1. Obtain 2005 total sales for the "specialty businesses and other" segment.
2. Obtain 2005 sales attributable to chemicals.
3. Compute chemicals-sales / total-sales and round to nearest whole percent.
4. Emit the result with a trailing "%".

The script is entirely deterministic and contains no hard-coded answer –
all numeric values are fetched from the SQLite database via the provided
abstractions.
"""

import argparse
from pathlib import Path

from tools import (
    get_segment_sales_for_year,
    get_chemical_sales_for_year,
    compute_percentage,
)

SEGMENT_NAME = "specialty businesses and other"
TARGET_YEAR = 2005


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer is written")
    args = parser.parse_args()

    # Step 1: fetch total segment sales for 2005
    total_sales = get_segment_sales_for_year(TARGET_YEAR, SEGMENT_NAME)
    if total_sales is None:
        raise ValueError(f"No sales data found for segment '{SEGMENT_NAME}' in {TARGET_YEAR}.")

    # Step 2: fetch chemicals sales for 2005
    chem_sales = get_chemical_sales_for_year(TARGET_YEAR)
    if chem_sales is None:
        raise ValueError(f"No chemicals sales data found for year {TARGET_YEAR}.")

    # Step 3: compute percentage
    pct = compute_percentage(chem_sales, total_sales)
    answer = f"{pct}%"

    # Step 4: persist answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
