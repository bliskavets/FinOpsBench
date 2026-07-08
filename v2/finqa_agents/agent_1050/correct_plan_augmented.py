#!/usr/bin/env python3
"""
correct_plan_augmented.py

Derive the answer to the question
    "What percentage of specialty businesses sales were due to chemicals sales in 2005?"
using ONLY the abstractions provided in `tools_augmented.py` (no direct SQL).

Reasoning chain (multi-hop):
1. Ask the DB which business units belong to the segment "specialty businesses and other".
2. For each of those units, fetch 2005 sales → build a list → sum to obtain the segment total.
3. Fetch the 2005 sales for the *Chemicals* unit (it is one of the units discovered in step 1).
4. Compute the rounded percentage of chemicals-sales over total-segment-sales.
5. Write the answer string (e.g., "76%") to the path supplied via `--output`.

No hard-coded numeric constants are used – every value is retrieved via the allowed tools.
"""

import argparse
from pathlib import Path
from tools_augmented import (
    get_business_units_for_segment,
    get_unit_sales_for_year,
    compute_percentage,
    sum_numbers,
)

SEGMENT_NAME = "specialty businesses and other"
TARGET_YEAR = 2005
CHEMICALS_UNIT_NAME = "Chemicals"  # expected to be in the unit list


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # Step 1: discover all business units for the target segment
    units = get_business_units_for_segment(SEGMENT_NAME)
    if not units:
        raise ValueError(f"No business units found for segment '{SEGMENT_NAME}'.")

    # Step 2: fetch 2005 sales for each unit and sum them → segment total
    unit_sales = []
    for unit in units:
        sales = get_unit_sales_for_year(unit, TARGET_YEAR)
        if sales is None:
            raise ValueError(f"Missing sales data for unit '{unit}' in {TARGET_YEAR}.")
        unit_sales.append(sales)

    total_segment_sales = sum_numbers(unit_sales)

    # Step 3: obtain 2005 Chemicals sales explicitly
    chem_sales = get_unit_sales_for_year(CHEMICALS_UNIT_NAME, TARGET_YEAR)
    if chem_sales is None:
        raise ValueError(f"Missing chemicals sales data for {TARGET_YEAR}.")

    # Step 4: compute percentage (rounded) and format
    pct = compute_percentage(chem_sales, total_segment_sales)
    answer = f"{pct}%"

    # Step 5: persist answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
