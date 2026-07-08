import argparse
from tools import list_available_years, get_year_end_balance, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Discover what years are present so we can be sure 2008 and 2009 exist
    available_years = list_available_years()
    if 2008 not in available_years or 2009 not in available_years:
        raise RuntimeError("Required years 2008 and 2009 are not present in the database")

    # Step 2: Retrieve the year-end balances for the two years of interest
    balance_2008 = get_year_end_balance(2008)
    balance_2009 = get_year_end_balance(2009)

    # Step 3: Compute the percentage change from 2008 to 2009
    pct_change = calculate_percentage_change(balance_2008, balance_2009)

    # Step 4: Format the answer with one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # Persist answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
