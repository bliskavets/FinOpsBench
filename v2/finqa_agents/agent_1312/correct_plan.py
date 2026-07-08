import argparse
from typing import List

# Import the abstractions (tools) that sit on top of the synthetic DB
from tools import (
    list_mst_operating_profit_years,
    get_mst_operating_profit,
    compute_arithmetic_mean,
    round_to_nearest_int,
)


def main():
    """Obtain MST operating-profit figures via the provided tools, compute the
    average for 2011-2013, round to the nearest integer, and persist the
    result to the path given by --output.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover which fiscal years are available. We only need 2011-2013
    #    but querying first keeps the logic generic.
    # ------------------------------------------------------------------
    all_years: List[int] = list_mst_operating_profit_years()

    # Filter to the target window (inclusive)
    target_years = [y for y in all_years if 2011 <= y <= 2013]

    # ------------------------------------------------------------------
    # 2) Fetch operating-profit values for each target year through the tool.
    # ------------------------------------------------------------------
    profits = [get_mst_operating_profit(y) for y in target_years]

    # Sanity-check that no value is missing; if any is None raise to fail fast
    if any(p is None for p in profits):
        missing = [y for y, p in zip(target_years, profits) if p is None]
        raise ValueError(f"Missing operating-profit data for years: {missing}")

    # ------------------------------------------------------------------
    # 3) Compute the arithmetic mean, then round to the nearest integer.
    # ------------------------------------------------------------------
    avg_profit = compute_arithmetic_mean(profits)
    avg_profit_int = round_to_nearest_int(avg_profit)

    # ------------------------------------------------------------------
    # 4) Persist the final answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(str(avg_profit_int))


if __name__ == "__main__":
    main()
