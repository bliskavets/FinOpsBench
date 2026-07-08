import argparse

from tools import (
    get_total_commercial_commitments,
    get_commitments_expiring_after_five_years,
    calculate_percentage,
    format_percentage,
)

"""
correct_plan.py
================
This script shows the *reference* (non-agent) solution that an automated
reasoning system is expected to reproduce with the help of the provided
tools.  It purposefully limits itself to calling the public tool functions
from tools.py and to doing only very light-weight arithmetic/formatting so
that every logical hop is transparent and inspectable.

Logical steps taken
-------------------
1. Fetch the *total* amount of commercial commitments disclosed.
2. Fetch the subtotal of commitments that mature **after five years**.
3. Compute the percentage represented by the >5-year bucket.
4. Format the percentage exactly as seen in the company filing
   (e.g. “.6%” instead of “0.6%”).

Running the script
------------------
$ python correct_plan.py --output answer.txt
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total commitments that mature after five years."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # Step 1 – retrieve data via tools
    total_commitments = get_total_commercial_commitments()  # in millions
    long_dated_commitments = get_commitments_expiring_after_five_years()  # in millions

    # Step 2 – compute the share (percentage)
    pct = calculate_percentage(long_dated_commitments, total_commitments, decimal_places=1)

    # Step 3 – format per disclosure convention
    answer = format_percentage(pct)

    # Persist result so that the evaluation harness can pick it up
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
