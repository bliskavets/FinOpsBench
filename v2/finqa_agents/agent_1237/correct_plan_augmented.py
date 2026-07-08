#!/usr/bin/env python3
"""
correct_plan_augmented.py

Reference implementation that shows how an *ideal* agent could solve the task
using ONLY the public tools from tools_augmented.py.

Target question:
    "what is the ratio of the professional fees to the other fees?"

Required reasoning chain (>= 3 hops):
    1. Discover which categories exist.
    2. Identify the correct category "reorganization" (case-insensitive).
    3. List the fiscal years for that category and pick 2013.
    4. List all item names for (category="reorganization", year=2013).
    5. Retrieve the individual amounts for "professional fees" and "other".
    6. Compute professional_fees / other, round to one decimal place.

The script mimics what an autonomous agent would have to do when faced with the
augmented database that contains many distractor categories, years and items.

It writes ONLY the final numeric answer to the file supplied via --output.
"""
from __future__ import annotations

import argparse
import sys
from typing import Optional, List

# ---------------------------------------------------------------------------
# Import ONLY the allowed public tools – exactly as an agent would do.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_years_for_category,
    list_items_for_category_year,
    get_amount_for_item,
)

# ---------------------------------------------------------------------------
# Helper utilities – not exposed as tools; purely internal for this reference
# implementation.
# ---------------------------------------------------------------------------

def _ci_find(target: str, options: List[str]) -> Optional[str]:
    """Return the *original* string from `options` that equals `target` ignoring case."""
    tgt = target.strip().lower()
    for opt in options:
        if opt.strip().lower() == tgt:
            return opt  # preserve canonical casing stored in DB
    return None


# ---------------------------------------------------------------------------
# Main solution logic
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute desired ratio via augmented tools.")
    parser.add_argument("--output", required=True, help="File to which the final answer will be written")
    args = parser.parse_args()

    # 1. Discover all categories
    cats = list_categories()

    # 2. Identify the reorganization category (case-insensitive)
    reorg_cat = _ci_find("reorganization", cats)
    if reorg_cat is None:
        print("Reorganization category not found in DB", file=sys.stderr)
        sys.exit(1)

    # 3. List years for that category and ensure 2013 is present
    yrs = list_years_for_category(reorg_cat)
    if 2013 not in yrs:
        print("Year 2013 not available for reorganization category", file=sys.stderr)
        sys.exit(1)

    # 4. List items for (reorganization, 2013)
    items = list_items_for_category_year(reorg_cat, 2013)

    prof_item = _ci_find("professional fees", items)
    other_item = _ci_find("other", items)

    if prof_item is None or other_item is None:
        print("Required item names not found", file=sys.stderr)
        sys.exit(1)

    # 5. Retrieve numeric amounts
    prof_amount = get_amount_for_item(reorg_cat, 2013, prof_item)
    other_amount = get_amount_for_item(reorg_cat, 2013, other_item)

    if prof_amount is None or other_amount is None:
        print("Amounts missing in DB", file=sys.stderr)
        sys.exit(1)

    # 6. Compute ratio and round to single decimal
    ratio = prof_amount / other_amount
    ratio_rounded = round(ratio, 1)

    # 7. Persist answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(ratio_rounded))


if __name__ == "__main__":
    main()
