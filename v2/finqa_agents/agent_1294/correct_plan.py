import argparse
from statistics import mean

from tools import list_years_with_reported_ending_balance, get_ending_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1: discover which fiscal years have data recorded
    years = list_years_with_reported_ending_balance()
    if not years:
        raise RuntimeError("No fiscal years with ending balance were found in the database.")

    # Step 2: fetch the ending balance for each year
    balances = [get_ending_balance(y) for y in years]

    # Step 3: compute the average (in millions) and round to one decimal place
    avg_balance = round(mean(balances), 1)

    # Step 4: write the answer
    with open(args.output, "w") as f:
        f.write(str(avg_balance))


if __name__ == "__main__":
    main()