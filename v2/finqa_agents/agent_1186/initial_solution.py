#!/usr/bin/env python3
"""
initial_solution.py
-------------------
This script contains a *deterministic* calculation of the answer to the question:

    "What was the percent of the change in the unrecognized tax benefits from 2008 to 2009?"

The figures are taken from the provided table in the scenario description.  According to that
source the balances of unrecognised tax benefits at 31 December were:
    • 2009: 77 million USD
    • 2008: 86 million USD

The percent change is computed as:
        (value_2009 - value_2008) / value_2008 * 100
and rounded to one decimal place (as is customary for reporting such a figure in the narrative).

The script accepts one argument:
    --output  path to a file where the answer string should be written.
"""

import argparse


def compute_percent_change(previous: float, current: float) -> float:
    """Return the percentage change from *previous* to *current* (positive if increase)."""
    return (current - previous) / previous * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Values extracted from the scenario table (in millions USD)
    balance_2008 = 86.0
    balance_2009 = 77.0

    percent_change = compute_percent_change(balance_2008, balance_2009)

    # Round to one decimal as in the expected answer string ("-10.5%")
    answer = f"{percent_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
