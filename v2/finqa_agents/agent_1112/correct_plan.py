import argparse
from tools import (
    list_years_with_equity_earnings_in_il,
    get_il_equity_earnings_for_year,
    max_of_list,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Discover which years have data for Equity Securities within Investing & Lending
    years = list_years_with_equity_earnings_in_il()

    # 2. For the specific time-frame in the question we need 2018, 2017 and 2016.
    target_years = [y for y in years if y in (2018, 2017, 2016)]

    # 3. Fetch the earnings figures for each of those years via the provided tool
    earnings_values = [get_il_equity_earnings_for_year(year) for year in target_years]

    # 4. Determine the largest value across the three years
    largest_earnings = max_of_list(earnings_values)

    # 5. Write the result to the designated output file
    with open(args.output, "w") as f:
        f.write(str(largest_earnings))

if __name__ == "__main__":
    main()