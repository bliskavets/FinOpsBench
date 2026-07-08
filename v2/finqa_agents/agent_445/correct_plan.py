import argparse
from typing import List

# Import the high-level tools that wrap the underlying DB
from tools import (
    list_tracked_years,
    get_tax_rate_for_year,
    calculate_average_rate,
)

def fetch_relevant_years(all_years: List[int]) -> List[int]:
    """Return the subset of fiscal years we care about: 2010, 2009 and 2008.
    The helper is future-proofed – if more years are stored later in the DB,
    we still isolate the three required ones.
    """
    target_set = {2010, 2009, 2008}
    return [y for y in all_years if y in target_set]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # 1. Ask the DB which fiscal years are available.
    years_available = list_tracked_years()

    # 2. Filter down to the years mentioned in the question.
    years_of_interest = fetch_relevant_years(years_available)

    # Sanity-check that we indeed found all three required years
    expected_years = {2010, 2009, 2008}
    if set(years_of_interest) != expected_years:
        raise ValueError("Database does not contain all the required fiscal years.")

    # 3. Retrieve the effective tax rate for each of the three years.
    rates = [get_tax_rate_for_year(year) for year in years_of_interest]

    # 4. Compute the arithmetic average rounded to one decimal place.
    average_rate = calculate_average_rate(rates)

    # 5. Persist the answer.
    with open(args.output, "w") as f:
        f.write(str(average_rate))

if __name__ == "__main__":
    main()
