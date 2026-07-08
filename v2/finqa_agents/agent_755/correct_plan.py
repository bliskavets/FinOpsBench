import argparse
from typing import List

# Import the abstractions ("tools") that are available to an agent
from tools import (
    list_available_grant_years,
    get_restricted_stock_grants,
    add_integers,
)


def calculate_total_restricted_grants(years: List[int]) -> int:
    """Helper that queries each year and returns the grand-total."""
    yearly_figures = []

    # 1. Pull the figure for every requested year via the dedicated tool
    for yr in years:
        shares = get_restricted_stock_grants(yr)
        yearly_figures.append(shares)

    # 2. Delegate arithmetic to the provided helper tool
    total = add_integers(yearly_figures)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Correct plan (as it would be executed by an ideal agent):
    #  a) Discover which fiscal years have data (tool: list_available_grant_years)
    #  b) For each of those years call get_restricted_stock_grants(year)
    #  c) Sum the returned integers with add_integers
    # ------------------------------------------------------------------

    available_years = list_available_grant_years()

    # The question explicitly asks for the three-year period (2011-2013)
    # Filter just in case the DB contains additional, distracting years.
    target_years = [yr for yr in available_years if yr in {2011, 2012, 2013}]

    total_grants = calculate_total_restricted_grants(target_years)

    # Write the answer to the designated output file as a plain string
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(total_grants))


if __name__ == "__main__":
    main()
