import argparse
import math

from tools import (
    list_years_for_region,
    get_expense_for_region_and_year,
    compute_average,
)


TARGET_REGION = "U.K."
YEARS_OF_INTEREST = {2016, 2017, 2018}


def truncate_to_2_decimals(value: float) -> float:
    """Return the value truncated (not rounded) to two decimal places."""
    return math.floor(value * 100) / 100.0


def main(output_path: str):
    # Step 1 – discover which of the requested years are available in the DB
    all_years = list_years_for_region(TARGET_REGION)
    selected_years = [yr for yr in all_years if yr in YEARS_OF_INTEREST]
    if len(selected_years) != len(YEARS_OF_INTEREST):
        missing = YEARS_OF_INTEREST - set(selected_years)
        raise ValueError(f"Missing data for years: {missing}")

    # Step 2 – fetch the expense figure for each year
    expenses = [
        get_expense_for_region_and_year(TARGET_REGION, yr) for yr in selected_years
    ]

    # Step 3 – compute the arithmetic mean
    avg_expense = compute_average(expenses)

    # Step 4 – truncate to two decimals as per the reporting convention in the
    # original document (43.666… ➔ 43.66)
    answer = truncate_to_2_decimals(avg_expense)

    # Persist the answer so the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(args.output)
