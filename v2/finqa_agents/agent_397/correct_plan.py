import argparse
from typing import List

from tools import (
    list_available_years_for_operating_profit,
    get_operating_profit_for_year,
)


def compute_average(values: List[int]) -> int:
    """Utility: returns the rounded arithmetic mean of a list of integers."""
    if not values:
        raise ValueError("Cannot compute average of empty list")
    return round(sum(values) / len(values))


def main():
    """Uses the high-level tools to compute the desired average and writes it out."""
    parser = argparse.ArgumentParser(
        description="Calculate the average Aeronautics operating profit (in millions) from 2008-2010."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to a file where the answer will be written.",
    )
    args = parser.parse_args()

    # Step 1: discover which years are available in the system and narrow to 2008-2010
    available_years = list_available_years_for_operating_profit()
    target_years = [y for y in available_years if 2008 <= y <= 2010]

    # Safety check: ensure we actually have the three years we expect
    expected_years = {2008, 2009, 2010}
    if set(target_years) != expected_years:
        missing = expected_years - set(target_years)
        raise RuntimeError(f"Database is missing operating profit data for years: {missing}")

    # Step 2: retrieve the profit for each of those years
    profits = [get_operating_profit_for_year(year) for year in sorted(target_years)]

    # Step 3: compute the average and output it
    average_profit = compute_average(profits)  # expected to be 1504

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(average_profit))


if __name__ == "__main__":
    main()
