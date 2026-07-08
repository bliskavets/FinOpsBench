#!/usr/bin/env python3
"""
correct_plan.py

This script demonstrates the *reference* solution that an autonomous agent is
expected to discover with the help of the high-level tools defined in
*tools.py*.

The task is to answer the following question:

    "What percentage of total AFUDC in 2016 accounted for allowance for
     borrowed funds used during construction?"

Only the public tools are used; no direct SQL is issued here.  The logic is
kept intentionally straightforward so that the ground-truth answer can be
compared against an agent’s reply during evaluation.
"""
from __future__ import annotations

import argparse
from pathlib import Path

# Import the public tools that the agent will also have access to
from tools import (
    get_borrowed_funds_allowance,
    get_other_funds_allowance,
)


def compute_percentage(year: int = 2016) -> str:
    """Return the desired percentage for *year* formatted with one decimal place."""
    borrowed = get_borrowed_funds_allowance(year)
    other = get_other_funds_allowance(year)

    total = borrowed + other
    if total == 0:
        raise ZeroDivisionError(f"Total AFUDC for year {year} is zero; cannot compute percentage.")

    pct = round(borrowed / total * 100, 1)
    return f"{pct}%"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the ground-truth answer using high-level tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage(2016)

    # Persist the answer so that the grader can read it later
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
