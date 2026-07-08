import argparse
from typing import List

from tools import list_years_with_rent_expense, get_rent_expense_for_year


TARGET_START_YEAR = 2011
TARGET_END_YEAR = 2013  # inclusive


def fetch_target_years() -> List[int]:
    """Return fiscal years that fall within 2011‒2013 (inclusive) and for which we have data."""
    years_available = list_years_with_rent_expense()
    return [y for y in years_available if TARGET_START_YEAR <= y <= TARGET_END_YEAR]


def compute_average_rent(years: List[int]) -> float:
    """Compute the average rent expense (in millions) for the provided fiscal years."""
    if not years:
        raise ValueError("No fiscal years supplied for average calculation.")
    total = 0.0
    for y in years:
        total += get_rent_expense_for_year(y)
    return total / len(years)


def main():
    parser = argparse.ArgumentParser(description="Compute the average rent expense for fiscal years 2011-2013.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be stored")
    args = parser.parse_args()

    target_years = fetch_target_years()
    avg_rent = compute_average_rent(target_years)

    # Round to one decimal place to match the reference answer format
    formatted_answer = round(avg_rent, 1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(formatted_answer))


if __name__ == "__main__":
    main()
