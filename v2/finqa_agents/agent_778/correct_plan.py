"""correct_plan.py
----------------------------------
Derives the answer to the question:
    "What is the total amount guaranteed by the parent company in 2016?"

The script MUST rely exclusively on the public tools defined in tools.py.  
It performs the following high-level steps:
    1. Discover which guarantee categories exist for 2016.
    2. For each category, obtain the guaranteed amount.
    3. Sum the amounts and output the total as a string.

The script is intentionally simple (no LLM / agent logic) and represents
the *ground-truth* reasoning that we expect an autonomous agent to
re-discover via tool calls.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from tools import (
    get_guarantee_categories,
    get_guarantee_amount,
)  # only public tools are imported


def compute_total_parent_guarantees(year: int) -> float:
    """Return the total amount (in millions) guaranteed by the parent company for *year*."""
    categories = get_guarantee_categories(year)
    # Defensive check: if the DB has no data for the year, raise an error so bugs are caught early.
    if not categories:
        raise ValueError(f"No guarantee categories found for year {year} in the database.")

    total = 0.0
    for cat in categories:
        total += get_guarantee_amount(year, cat)
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute total parent-company guarantees for 2016.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    # Task requirement: compute for 2016 according to the scenario description.
    answer = compute_total_parent_guarantees(2016)

    # Persist as plain text so that automated grading can easily read it.
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
