"""
correct_plan_augmented.py
--------------------------------
Authoritative (non-agent) implementation that mirrors the *intended* multi-hop
reasoning path an agent should discover when using the **augmented** tools.

Task to solve (same as before):
    What was the change in unrecognized tax benefits between 2007 and 2008?

Available abstractions from tools_augmented.py
    1. get_year_end_balance(year)  -> int   # fetch DEC-31 balance for a year
    2. calculate_difference(a, b)  -> int   # signed arithmetic diff (a – b)
    3. magnitude(x)                -> int   # absolute value

The correct chain of calls is therefore:
    • Retrieve 2007 year-end balance
    • Retrieve 2008 year-end balance
    • Compute signed difference (2008 – 2007)
    • Convert to absolute magnitude

The final integer is written to the file specified via --output.
"""

import argparse
from tools_augmented import (
    get_year_end_balance,
    calculate_difference,
    magnitude,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in unrecognized tax benefits between 2007 and 2008 using augmented tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the resulting answer (plain integer) will be stored.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Grab the year-end balances separately (tool #1)
    # ------------------------------------------------------------------
    balance_2007 = get_year_end_balance(2007)
    balance_2008 = get_year_end_balance(2008)

    # ------------------------------------------------------------------
    # Step-2: Compute the signed difference (tool #2)
    #          diff = balance_2008 – balance_2007
    # ------------------------------------------------------------------
    signed_diff = calculate_difference(balance_2008, balance_2007)

    # ------------------------------------------------------------------
    # Step-3: Take the absolute magnitude (tool #3) to express the *change*
    # ------------------------------------------------------------------
    change_value = magnitude(signed_diff)

    # ------------------------------------------------------------------
    # Step-4: Persist the result so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_value))


if __name__ == "__main__":
    main()