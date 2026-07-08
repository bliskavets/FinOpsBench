import argparse
from typing import List

from tools import (
    list_available_rent_years,
    get_annual_rent_expense,
    get_future_minimum_lease_total,
)


TARGET_YEARS = {2006, 2007, 2008}


def select_relevant_years(all_years: List[int]) -> List[int]:
    """Return the intersection of TARGET_YEARS with the years present in the DB, sorted ascending."""
    return sorted([y for y in all_years if y in TARGET_YEARS])


def aggregate_rent(years: List[int]) -> float:
    """Sum the rent expenses (in millions) for the supplied years."""
    total = 0.0
    for year in years:
        total += get_annual_rent_expense(year)
    return total


def compute_percentage(numerator: float, denominator: float) -> str:
    """Return rounded whole-number percentage string (e.g., '66%')."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    percent = round((numerator / denominator) * 100)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the requested lease rent percentage using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1. Discover which fiscal years are available in the database.
    available_years = list_available_rent_years()

    # 2. Keep only 2006, 2007, 2008 (problem statement target years).
    years_to_use = select_relevant_years(available_years)
    if len(years_to_use) != 3:
        raise ValueError("Database does not contain all required years (2006, 2007, 2008).")

    # 3. Sum the rent expenses for those years.
    total_rent_mn = aggregate_rent(years_to_use)

    # 4. Retrieve the future minimum lease payments total.
    future_min_mn = get_future_minimum_lease_total()

    # 5. Compute percentage.
    answer = compute_percentage(total_rent_mn, future_min_mn)

    # 6. Persist answer.
    with open(args.output, "w") as fout:
        fout.write(answer)


if __name__ == "__main__":
    main()
