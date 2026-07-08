"""correct_plan.py
--------------------------------------------------
Deterministic reference implementation that answers the
question using ONLY the public tools defined in ``tools.py``.

Question restated for clarity:
    What was the *sum* of total expense for the supplemental plan
    from 2008 to 2010 (inclusive)?

The solution chains two tools in a multi-step fashion:
    1. ``list_available_supplemental_years`` – to discover which
       calendar years are present in the database.
    2. ``get_supplemental_expense_for_year`` – called once per
       relevant year to retrieve the numeric amounts.

The script then aggregates the numbers and writes the formatted
answer to the path supplied via ``--output``.
"""
from __future__ import annotations

import argparse
from typing import List

from tools import (
    list_available_supplemental_years,
    get_supplemental_expense_for_year,
)

###############################################################################
# Helper utilities
###############################################################################

def _format_answer(value: float) -> str:
    """Pretty-print a float so that superfluous zeros/decimal points are
    stripped, e.g. 2.90000 -> "2.9", 3.000 -> "3".
    """
    return ("%f" % value).rstrip("0").rstrip(".")


def _select_relevant_years(available: List[int]) -> List[int]:
    """Return the subset of *available* years that fall within the period
    2008–2010 inclusive.  Keeping this as a dedicated helper makes it
    explicit that not every year returned by the tool is necessarily
    relevant to a specific question.
    """
    return [y for y in available if 2008 <= y <= 2010]

###############################################################################
# Main entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the sum of supplemental-plan expenses for 2008–2010 using public tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    # 1️⃣  Discover what data exists
    years_available = list_available_supplemental_years()
    years_of_interest = _select_relevant_years(years_available)

    # 2️⃣  Retrieve individual expense figures
    expenses = [get_supplemental_expense_for_year(y) for y in years_of_interest]

    # 3️⃣  Aggregate and format answer
    total_expense = sum(expenses)
    answer_str = _format_answer(total_expense)

    # 4️⃣  Persist result
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
