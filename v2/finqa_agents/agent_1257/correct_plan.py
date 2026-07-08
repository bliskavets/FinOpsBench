import argparse
from typing import List

from tools import list_available_years, get_operating_profit, compute_average


TARGET_YEARS = {2011, 2012, 2013}


def gather_operating_profits(years: List[int]):
    """Return operating profits for the intersection of TARGET_YEARS and the provided list."""
    in_scope = sorted([year for year in years if year in TARGET_YEARS])
    if len(in_scope) != len(TARGET_YEARS):
        missing = TARGET_YEARS.difference(in_scope)
        raise ValueError(f"Database is missing data for years: {missing}")
    return [get_operating_profit(year) for year in in_scope]


def main():
    parser = argparse.ArgumentParser(description="Compute average operating profit for Space Systems 2011-2013.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1. Discover what years exist in the DB
    available_years = list_available_years()

    # 2. Collect operating profits for the target window
    profits = gather_operating_profits(available_years)

    # 3. Compute average and round to nearest integer (as per example answer)
    avg_profit = round(compute_average(profits))

    answer_str = str(int(avg_profit))

    with open(args.output, "w") as f:
        f.write(answer_str)

    # Print for convenience when running interactively
    print(answer_str)


if __name__ == "__main__":
    main()