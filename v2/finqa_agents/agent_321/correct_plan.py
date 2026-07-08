import argparse
from pathlib import Path

# Import the tools we prepared for the basic environment ----------------------
from tools import (
    list_business_units,
    get_latest_operating_profit_increase,
)

"""
correct_plan.py

This script demonstrates the *reference* reasoning chain an agent is expected
to reproduce by means of tool-calls in order to answer the question:
    "What was the ratio of the increase in the operating profit for m&fc to pt&ts?"

High-level reasoning chain (mirrors how an LLM should think):
1. Discover which business units exist.            -> list_business_units()
2. Retrieve the most recent operating-profit increase for M&FC. -> get_latest_operating_profit_increase("M&FC")
3. Retrieve the most recent operating-profit increase for PT&TS.-> get_latest_operating_profit_increase("PT&TS")
4. Compute the ratio M&FC_increase / PT&TS_increase.
5. Return the result as an *integer* string when it divides exactly.

Although step #1 is not strictly necessary for a hard-coded script, we include
it so the reference solution exercises the same tools an autonomous agent is
expected to call.
"""


def main():
    # ---------------------------------------------------------------------
    # 1. Discover the universe of business units (demonstrative purpose).
    # ---------------------------------------------------------------------
    available_units = list_business_units()
    if "M&FC" not in available_units or "PT&TS" not in available_units:
        raise ValueError("Required business units are missing from the DB")

    # ---------------------------------------------------------------------
    # 2 & 3. Fetch the latest operating-profit increases for both units.
    # ---------------------------------------------------------------------
    mfc_increase = get_latest_operating_profit_increase("M&FC")
    ptts_increase = get_latest_operating_profit_increase("PT&TS")

    if mfc_increase is None or ptts_increase is None:
        raise ValueError("Could not retrieve profit increases for both units")

    # ---------------------------------------------------------------------
    # 4. Compute the ratio.
    # ---------------------------------------------------------------------
    ratio = mfc_increase / ptts_increase

    # ---------------------------------------------------------------------
    # 5. Convert to string – if the ratio is an integer, drop decimals.
    # ---------------------------------------------------------------------
    answer: str
    if abs(ratio - round(ratio)) < 1e-9:
        answer = str(int(round(ratio)))
    else:
        # Keep up to 6 decimal places for non-integer values (not needed here)
        answer = f"{ratio:.6f}".rstrip("0").rstrip(".")

    # ---------------------------------------------------------------------
    # Handle CLI I/O.
    # ---------------------------------------------------------------------
    parser = argparse.ArgumentParser("Reference solution for ratio question")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
