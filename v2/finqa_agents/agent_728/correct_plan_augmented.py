"""correct_plan_augmented.py
--------------------------------------------------
Deterministic reference implementation that answers the
question using ONLY the public tools defined in
``tools_augmented.py``.

Target question (restated):
    What was the *sum* of total expense for the supplemental plan
    from 2008 through 2010 inclusive?

The augmented toolset contains many distractions.  The solution
below purposely chains several distinct tools so that an LLM agent
must reason across multiple hops:
    1. ``list_all_plan_names``           – discover available plans.
    2. ``get_plan_id_by_name``           – translate the human-name of
                                          the supplemental plan to its
                                          internal ``plan_id``.
    3. ``list_available_years_for_plan`` – enumerate which calendar
                                          years contain data for that
                                          plan.
    4. ``get_expense_for_plan_year``     – retrieve the numeric amount
                                          for each relevant year.
The script then aggregates the numbers and writes the formatted
answer to the path supplied via ``--output``.
"""
from __future__ import annotations

import argparse
from typing import List

# ---------------------------------------------------------------------------
# Public tools (agent-visible abstractions over the DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id_by_name,
    list_available_years_for_plan,
    get_expense_for_plan_year,
)

###############################################################################
# Helper utilities (internal only)
###############################################################################

def _identify_supplemental_plan_name(plan_names: List[str]) -> str:
    """Return the canonical name of the *supplemental* plan.

    The augmented DB stores the plan we care about under the exact
    name "Supplemental Savings Plan".  We locate it in a case-insensitive
    manner to be robust to any accidental capitalisation changes.
    """
    for name in plan_names:
        if name.lower().startswith("supplemental"):
            return name
    raise ValueError("Could not find the Supplemental Savings Plan in DB.")


def _filter_year_range(years: List[int], start: int, end: int) -> List[int]:
    """Return the subset of *years* that fall within ``start`` … ``end`` (inclusive)."""
    return [y for y in years if start <= y <= end]


def _format_answer(value: float) -> str:
    """Prettify a float by stripping trailing zeros and dots (e.g. 2.90000 → "2.9")."""
    return ("%f" % value).rstrip("0").rstrip(".")

###############################################################################
# Main entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the sum of supplemental-plan expenses for 2008–2010 using augmented tools.")
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    # 1️⃣  Discover all plan names and locate the supplemental plan
    all_plan_names = list_all_plan_names()
    supplemental_name = _identify_supplemental_plan_name(all_plan_names)

    # 2️⃣  Map human-readable name -> internal plan_id
    plan_id = get_plan_id_by_name(supplemental_name)

    # 3️⃣  Determine which years have data for that plan
    available_years = list_available_years_for_plan(plan_id)
    target_years = _filter_year_range(available_years, 2008, 2010)

    # 4️⃣  Fetch the per-year expense amounts
    expenses = [get_expense_for_plan_year(plan_id, y) for y in target_years]

    # 5️⃣  Aggregate & format answer
    total_expense = sum(expenses)
    answer_str = _format_answer(total_expense)

    # 6️⃣  Persist result
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
