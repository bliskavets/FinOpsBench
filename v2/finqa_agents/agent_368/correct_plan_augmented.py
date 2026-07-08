import argparse

from tools_augmented import (
    get_location_id,
    get_cash_category_id,
    list_available_years,
    get_cash_amount_billion,
    compute_difference,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute increase between FY-2012 and FY-2011 foreign-held cash for the company"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer should be written",
    )
    args = parser.parse_args()

    # Step-1: Resolve IDs for the relevant location and cash category
    foreign_loc_id = get_location_id("Foreign Subsidiaries")
    cash_cat_id = get_cash_category_id("Cash, Cash Equivalents & Marketable Securities")

    # Step-2: Enumerate fiscal years that have data for this (location, category)
    years = list_available_years(foreign_loc_id, cash_cat_id)
    if len(years) < 2:
        raise ValueError("Need at least two fiscal years of data to compute an increase/decrease.")

    # Step-3: Identify the latest year and the one immediately before it
    latest_year = years[-1]  # years is sorted ascending
    try:
        prev_year_index = years.index(latest_year) - 1
        previous_year = years[prev_year_index]
    except (ValueError, IndexError):
        raise ValueError("Unable to determine previous fiscal year from data list.")

    # Step-4: Retrieve the cash amounts (in billions USD) for both fiscal years
    latest_amount = get_cash_amount_billion(latest_year, foreign_loc_id, cash_cat_id)
    previous_amount = get_cash_amount_billion(previous_year, foreign_loc_id, cash_cat_id)

    # Step-5: Compute the increase and round to one decimal place
    difference = compute_difference(latest_amount, previous_amount)

    # Step-6: Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
