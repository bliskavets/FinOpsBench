#!/usr/bin/env python3
"""
initial_solution.py

This script reproduces – in plain Python – the calculation that leads to the
correct answer for the given financial‐statement question.

The question is:
    "for 2012 quarterly residential mortgage repurchase claims, what was the
     change in millions between originations from first and second quarter of
     2007?"

From the narrative we learn that the 2012 quarterly data are broken out by
calendar quarter-ends:
    • 31-Dec-2012 (Q4-12)
    • 30-Sep-2012 (Q3-12)
    • 30-Jun-2012 (Q2-12)
    • 31-Mar-2012 (Q1-12)
    • 31-Dec-2011 (Q4-11)

The row of interest (‘2007’ vintage) looks like this (values are in millions
of USD):
    2007: 45	137	182	100	90
            ^    ^     ^     ^    ^
           Q4   Q3    Q2    Q1   Q4-11

The “first quarter” referred to in common corporate-report language is the
three months ending 31-Mar (Q1), and the “second quarter” is the three months
ending 30-Jun (Q2).  Hence, for the 2007-vintage loans we must compare the
unresolved repurchase claim balances recorded at 31-Mar-2012 (Q1-12) and
30-Jun-2012 (Q2-12).

Those balances are 100 million and 90 million respectively, yielding a
quarter-to-quarter change of +10 million.

The script below encodes the 2007-row figures extracted from the table, then
performs the difference, and finally writes the answer (the integer 10) to the
file supplied via the --output CLI argument.
"""

import argparse
import json

# ---------------------------------------------------------------------------
# Hard-coded snippet of the table (only the row and columns we need).
# ---------------------------------------------------------------------------
TABLE_2007 = {
    "december 31 2012": 45,
    "september 30 2012": 137,
    "june 30 2012": 182,      # Q2-12
    "march 31 2012": 100,      # Q1-12
    "december 312011": 90,
}

# Mapping from human quarter descriptors to the exact column labels
Q1_2012_COL = "march 31 2012"
Q2_2012_COL = "june 30 2012"


def main(output_path: str) -> None:
    # Extract the two balances
    q1_balance = TABLE_2007[Q1_2012_COL]
    q2_balance = TABLE_2007[Q2_2012_COL]

    # Compute the change (absolute difference, sign preserved)
    change_millions = q2_balance - q1_balance

    # The problem statement expects the raw numeric answer (no units) as text.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(change_millions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial deterministic solution for the synthetic env task")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
