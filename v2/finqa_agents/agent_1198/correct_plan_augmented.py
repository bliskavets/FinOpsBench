import argparse
from typing import List

from tools_augmented import (
    list_rent_years,
    get_total_rent_for_year_thousand,
    get_lease_total_thousand,
    convert_thousand_to_million,
)

# Target fiscal years stated by the question
TARGET_YEARS = {2006, 2007, 2008}


def choose_relevant_years(all_years: List[int]) -> List[int]:
    """Return the intersection of all_years with TARGET_YEARS, sorted."""
    return sorted([y for y in all_years if y in TARGET_YEARS])


def aggregate_rent_for_years(years: List[int]) -> float:
    """Sum rent (in THOUSANDS) for the provided fiscal years."""
    total_thousand = 0.0
    for yr in years:
        total_thousand += get_total_rent_for_year_thousand(yr)
    return total_thousand


def compute_percentage(numerator_million: float, denominator_million: float) -> str:
    if denominator_million == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct = round((numerator_million / denominator_million) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute lease rent percentage using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Discover all years that have rent details.
    available_years = list_rent_years()

    # 2. Filter to the years of interest (2006-2008).
    years = choose_relevant_years(available_years)
    if len(years) != 3:
        raise ValueError("Database does not contain complete rent information for 2006-2008.")

    # 3. Aggregate rent for those years (still in thousands).
    total_rent_thousand = aggregate_rent_for_years(years)

    # 4. Retrieve the future minimum lease payments total (operating category).
    future_min_thousand = get_lease_total_thousand("operating")

    # 5. Convert both figures to millions for easier human-readable ratio.
    total_rent_million = convert_thousand_to_million(total_rent_thousand)
    future_min_million = convert_thousand_to_million(future_min_thousand)

    # 6. Compute percentage and output.
    answer = compute_percentage(total_rent_million, future_min_million)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
