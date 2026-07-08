import argparse
from typing import List

# Import tools created in tools.py
from tools import list_years_with_diluted_share_data, get_weighted_avg_diluted_shares

def pick_relevant_years(years: List[int]):
    """Return the two consecutive years we need: 2013 and 2014.

    The question asks for the change from 2013 to 2014, so we make
    sure both years exist in the database and return them as a tuple
    (earlier_year, later_year).
    """
    if 2013 in years and 2014 in years:
        return 2013, 2014
    else:
        raise ValueError("Required years 2013 and 2014 are not present in the database.")


def compute_change(old_value: float, new_value: float) -> str:
    """Compute the change between two numbers and format with one decimal."""
    change = new_value - old_value  # 2014 minus 2013
    return f"{change:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1. Discover which years are available via the helper tool.
    available_years = list_years_with_diluted_share_data()

    # 2. Extract the specific two years we need.
    year_2013, year_2014 = pick_relevant_years(available_years)

    # 3. Fetch the weighted-average diluted share counts for each year.
    shares_2013 = get_weighted_avg_diluted_shares(year_2013)
    shares_2014 = get_weighted_avg_diluted_shares(year_2014)

    if shares_2013 is None or shares_2014 is None:
        raise ValueError("Missing share data for one of the required years.")

    # 4. Compute the change (2014 – 2013).
    answer = compute_change(shares_2013, shares_2014)  # Note: function expects old, new order

    # 5. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()