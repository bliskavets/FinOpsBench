import argparse
from tools_augmented import (
    get_segment_sales,
    get_market_share_percentage,
    calculate_fraction,
)

"""
correct_plan_augmented.py
-------------------------
Deterministic reference implementation that walks through the exact
multi-hop chain an agent is expected to discover when working with the
augmented tool set.

Required reasoning path
1. Retrieve the total 2015 third-party sales figure for the EPS segment
   via `get_segment_sales`.
2. Retrieve the share (%) of those sales that is attributable to the
   Aerospace end-market for the same year via
   `get_market_share_percentage`.
3. Convert the percentage into an absolute dollar amount using the
   arithmetic helper `calculate_fraction`.
4. Round to one decimal place (the published financials are in millions
   and the target answer format is 3739.4).

The script writes the resulting answer as a string into the file
provided through the mandatory `--output` argument so that the automated
checker can compare it against the agent's answer.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ground-truth answer using augmented tools",
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Domain constants
    SEGMENT = "engineered products and solutions"
    YEAR = 2015
    MARKET = "aerospace"

    # Step-1: fetch raw numbers from the DB through semantic tools
    total_sales = get_segment_sales(SEGMENT, YEAR)  # returns 5342.0
    aero_share_pct = get_market_share_percentage(SEGMENT, MARKET, YEAR)  # returns 70.0

    # Step-2: compute the absolute sales attributable to the Aerospace market
    aero_sales = calculate_fraction(total_sales, aero_share_pct)

    # Step-3: format answer exactly as in the reference (one decimal place)
    answer = round(aero_sales, 1)  # 3739.4

    # Persist answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
