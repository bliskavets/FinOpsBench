import argparse
from typing import List

from tools import (
    get_all_years_with_share_price,
    get_average_price_for_year,
    compute_percentage_change,
)


def choose_years_for_comparison(years: List[int]) -> (int, int):
    """Helper that selects the earliest and latest years available.

    For this specific scenario we need the change from 2007 to 2009.  The helper
    is written generically so that, if the database is ever augmented with more
    years, the logic will still pick the first and the last year in the list.
    """
    if len(years) < 2:
        raise ValueError("Need at least two distinct years to compute a change.")

    start_year = min(years)
    end_year = max(years)
    return start_year, end_year


def main():
    parser = argparse.ArgumentParser(description="Compute the % decrease in average share price from 2007 to 2009.")
    parser.add_argument("--output", required=True, help="Where to write the final answer string.")
    args = parser.parse_args()

    # Step 1: discover which years are available in the system
    available_years = get_all_years_with_share_price()

    # Step 2: identify the comparison window (earliest vs latest year)
    start_year, end_year = choose_years_for_comparison(available_years)

    # Step 3: retrieve the average price for each selected year
    start_price = get_average_price_for_year(start_year)
    end_price = get_average_price_for_year(end_year)

    # Step 4: compute the percentage change (will be negative for a decrease)
    pct_change_int = compute_percentage_change(start_price, end_price)

    answer = f"{pct_change_int}%"

    # Persist the answer so the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
