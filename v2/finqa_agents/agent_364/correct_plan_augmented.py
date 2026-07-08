#!/usr/bin/env python
"""
correct_plan_augmented.py  (Step 7)
===================================
Derives the answer to the question

    What is the difference between the statutory tax rate and the effective
    tax rate for international operations in 2018?

using *only* the public interface that lives in `tools_augmented.py`.

Compared with the minimal (non-augmented) solution, the augmented database
stores the relevant figure split into *quarterly* rows.  Therefore we have to
aggregate four independent tool calls (one per quarter) and perform additional
sanity checks along the way.

Logical steps implemented below
--------------------------------
1. Discover every tax-adjustment category via `list_adjustment_categories()`.
2. Select the one that refers to international operations (substring
   "international", case-insensitive).
3. Query which fiscal years exist for that category using
   `get_available_years_for_category()` and verify that 2018 is available.
4. For that category/year iterate over quarters 1–4 and call
   `get_quarterly_adjustment()` to collect the four numbers.
5. Sum the quarterly numbers → annual adjustment (expected **-7.3**).
6. Persist the answer as a plain string to the path passed via `--output`.

No direct SQL access is used – only the officially exposed tools.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from tools_augmented import (
    list_adjustment_categories,
    get_available_years_for_category,
    get_quarterly_adjustment,
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def pick_international_category(categories: List[str]) -> str:
    """Return the first category whose name contains the word 'international'.

    Raises a RuntimeError if none is found so that logic errors do not stay
    silent.
    """
    for cat in categories:
        if "international" in cat.lower():
            return cat
    raise RuntimeError("No category related to international operations was found in the database.")


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Step 1 – list categories
    categories = list_adjustment_categories()

    # Step 2 – locate the international one
    intl_category = pick_international_category(categories)

    # Step 3 – verify that fiscal year 2018 exists for that category
    years_available = get_available_years_for_category(intl_category)
    if 2018 not in years_available:
        raise RuntimeError(f"Fiscal year 2018 not present for category '{intl_category}'. Years available: {years_available}")

    # Step 4 – fetch four quarterly values and sum them up
    quarterly_values = []
    for q in range(1, 5):
        val = get_quarterly_adjustment(year=2018, category_name=intl_category, quarter=q)
        if val is None:
            raise RuntimeError(f"Missing data for {intl_category}, 2018 Q{q}.")
        quarterly_values.append(val)

    annual_total = sum(quarterly_values)

    # Step 5 – write the answer exactly as required (no formatting surprises)
    with Path(output_path).open("w", encoding="utf-8") as fh:
        fh.write(str(annual_total))


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using the augmented tool set.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)
