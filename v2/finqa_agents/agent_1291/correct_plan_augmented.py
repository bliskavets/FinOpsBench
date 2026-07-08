import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    find_company_id,
    list_years_for_company,
    get_cumulative_value_for_company,
)

TARGET_COMPANY = "jpmorgan chase"
PERIOD_START_YEAR = 2013  # as defined in the scenario (investment on 31-Dec-2013)
PERIOD_END_YEAR = 2018    # five-year cumulative value reported for 31-Dec-2018
PERIOD_LENGTH = PERIOD_END_YEAR - PERIOD_START_YEAR  # 5 years


def choose_valid_years(years: List[int]) -> None:
    """Simple sanity check that our required years exist in the DB."""
    if PERIOD_START_YEAR not in years or PERIOD_END_YEAR not in years:
        raise ValueError("Required years not present for the company.")


def compute_average_uncompounded(ending_value: float, num_years: int) -> float:
    """Average un-compounded annual return given an ending cumulative value that
    started at 100. (e.g. 189.57 -> 37.914%)"""
    return ending_value / num_years


def format_pct(val: float, precision: int = 1) -> str:
    return f"{round(val, precision):.{precision}f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute JPMorgan average un-compounded return"
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # 1. Resolve company name to internal id.
    comp_id = find_company_id(TARGET_COMPANY)

    # 2. Discover which calendar years exist for this company.
    years_available = list_years_for_company(comp_id)

    # 3. Validate that the five-year window (2013-2018) exists.
    choose_valid_years(years_available)

    # 4. Retrieve the cumulative total-return value for the END year (2018).
    ending_value = get_cumulative_value_for_company(comp_id, PERIOD_END_YEAR)

    # 5. Compute average un-compounded annual return.
    avg_return_pct = compute_average_uncompounded(ending_value, PERIOD_LENGTH)

    # 6. Format as percentage with one decimal place.
    answer = format_pct(avg_return_pct, 1)

    # 7. Persist result.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
