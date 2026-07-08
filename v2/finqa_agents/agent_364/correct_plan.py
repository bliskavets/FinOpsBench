#!/usr/bin/env python
"""
correct_plan.py  (Step 4)
========================
A deterministic script that derives the answer to the question
    "What is the difference between the statutory tax rate and the effective tax rate for international operations in 2018?"
using *only* the public tool interface defined in tools.py.

The solution purposefully performs the following reasoning steps:

1. Discover all adjustment categories that exist in the finance database via
   `list_financial_adjustment_categories()`.
2. Identify which of these categories refers to international operations.  To
   keep the logic generic (and not hard-coding the full category name), the
   script selects the first category whose name *contains* the substring
   "international" (case-insensitive).
3. Fetch the numeric adjustment for the chosen category and the fiscal year
   2018 by calling `get_tax_adjustment_amount(year=2018, category=...)`.
4. Write that numeric value as a string into the path passed via `--output`.

The resulting output should be the string "-7.3", which matches the correct
answer supplied during dataset creation.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

from tools import (
    list_financial_adjustment_categories,
    get_tax_adjustment_amount,
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def find_international_category(categories: list[str]) -> Optional[str]:
    """Return the first category name that refers to international operations.

    The function performs a case-insensitive substring test for the word
    "international".  `None` is returned if no such category exists.
    """
    for cat in categories:
        if "international" in cat.lower():
            return cat
    return None


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Step 1 – list all available adjustment categories.
    all_categories = list_financial_adjustment_categories()

    # Step 2 – pick the one related to international operations.
    intl_cat = find_international_category(all_categories)
    if intl_cat is None:
        raise RuntimeError("Could not locate a category related to international operations. Available: "
                           + ", ".join(all_categories))

    # Step 3 – grab the 2018 amount for that category.
    amount = get_tax_adjustment_amount(year=2018, category=intl_cat)
    if amount is None:
        raise RuntimeError(f"No amount recorded for category '{intl_cat}' in 2018.")

    # Step 4 – persist the answer exactly as string.
    with Path(output_path).open("w", encoding="utf-8") as fh:
        # Ensure we keep the original float representation (no extra '.0').
        fh.write(str(amount))


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using available tools.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)
