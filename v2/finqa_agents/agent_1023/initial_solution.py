#!/usr/bin/env python
"""
initial_solution.py

This script derives the correct answer for the question:
"what is the total value of restricted stock units outstanding at october 30 , 2010?"

It utilises the data provided in the scenario description (specifically the small table
summarising restricted stock-unit activity).  The total value is obtained by multiplying

a) the number of restricted stock units that are outstanding at 30 October 2010, and
b) the weighted-average grant-date fair value per share for those units.

Table excerpt (already given in the scenario):
--------------------------------------------------------------------------
| restricted stock units outstanding at october 30 2010 |  1265  | $28.21 |
--------------------------------------------------------------------------

Hence:  1265 units × 28.21 USD/unit = 35 685.65 USD
The problem expects the answer rounded to one decimal place → 35 685.7
"""
import argparse
import json
from decimal import Decimal, ROUND_HALF_UP

def main():
    parser = argparse.ArgumentParser(description="Compute the total value of RSUs outstanding on 30 Oct 2010")
    parser.add_argument("--output", required=True, help="Path to output file that will contain the answer")
    args = parser.parse_args()

    # Values extracted from the provided table in the scenario description.
    units_outstanding = 1265  # number of restricted stock units
    grant_date_fair_value = Decimal("28.21")  # USD per unit

    # Compute total value
    total_value = (grant_date_fair_value * units_outstanding).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    # Convert to string exactly as required (e.g., "35685.7")
    answer_str = str(total_value)

    # Persist answer to the specified output path.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()