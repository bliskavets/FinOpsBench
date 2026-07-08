#!/usr/bin/env python3
"""
correct_plan_augmented.py
-------------------------
Derives the answer to the question

    For pension expense, does a .5% (0.5 %) decrease in discount rate have a
    greater impact than a .5% (0.5 %) decrease in expected long-term return on
    assets?

using ONLY the functions exposed from ``tools_augmented.py``.  The script
follows a realistic multi-step reasoning chain similar to what an autonomous
agent would have to perform:

1. Discover all assumption *categories* that exist in the database.
2. Identify the two categories relevant to the question (discount rate vs.
   expected return on assets).
3. Within each category, list every assumption-change descriptor and select
   the one that represents a 0.5 % decrease.
4. Determine the latest fiscal year available in the data (serves as the time
   context for the comparison).
5. Fetch the numeric impact on pension expense for each of the two
   assumption-changes in that fiscal year.
6. Compare the two impacts and map the result to the required "yes" / "no"
   answer.

The final answer is written to the path supplied via ``--output``.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from tools_augmented import (
    list_assumption_categories,
    list_assumption_changes_for_category,
    get_latest_fiscal_year,
    get_impact_for_change_and_year,
    compare_impacts,
)

# ---------------------------------------------------------------------------
# Helper utilities (kept deliberately generic – no hard-coded DB IDs)
# ---------------------------------------------------------------------------

def _pick_category(categories: List[str], keyword: str) -> str:
    """Return the unique category whose name contains *keyword* (case-insensitive)."""
    matches = [c for c in categories if keyword.lower() in c.lower()]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one category containing '{keyword}', found: {matches}"
        )
    return matches[0]


def _pick_change(changes: List[str], required_phrases: List[str]) -> str:
    """Return the unique change description that contains *all* phrases provided."""
    def _match(desc: str) -> bool:
        return all(p.lower() in desc.lower() for p in required_phrases)

    matches = [c for c in changes if _match(c)]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one change matching {required_phrases}, found: {matches}"
        )
    return matches[0]

# ---------------------------------------------------------------------------
# Main execution logic
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Discover available categories.
    all_categories = list_assumption_categories()

    # 2. Identify the two relevant categories using robust keyword matching.
    discount_cat = _pick_category(all_categories, "discount rate")
    expected_return_cat = _pick_category(all_categories, "expected return")

    # 3. Within each category, locate the required 0.5 % *decrease* descriptors.
    dr_changes = list_assumption_changes_for_category(discount_cat)
    er_changes = list_assumption_changes_for_category(expected_return_cat)

    dr_change_desc = _pick_change(dr_changes, [".5%", "decrease"])
    er_change_desc = _pick_change(er_changes, [".5%", "decrease"])

    # 4. Use the helper to discover the latest fiscal year available.
    latest_year = get_latest_fiscal_year()

    # 5. Fetch the numeric impacts for that year.
    dr_impact = get_impact_for_change_and_year(dr_change_desc, latest_year)
    er_impact = get_impact_for_change_and_year(er_change_desc, latest_year)

    # 6. Compare impacts and map to yes/no according to the original wording.
    comparison = compare_impacts(dr_impact, er_impact)  # "greater" | "less" | "equal"
    answer = "yes" if comparison == "greater" else "no"

    # 7. Persist the result.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()