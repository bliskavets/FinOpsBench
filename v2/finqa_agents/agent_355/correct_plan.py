import argparse
from tools import list_available_years, get_allowance_balance, compute_average

def main():
    parser = argparse.ArgumentParser(description="Follow the correct multi-step plan to answer the question.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # 1. Discover all years for which bad-debt allowance balances are stored
    available_years = list_available_years()  # e.g. [2012, 2011, 2010]
    if len(available_years) < 3:
        raise ValueError("The database must contain at least three years of data to compute the requested average.")

    # 2. Select the three most recent years (the question says "past three years")
    three_most_recent = available_years[:3]

    # 3. Retrieve the year-end balance for each of those years
    balances = [get_allowance_balance(year) for year in three_most_recent]

    # 4. Compute their arithmetic mean, rounded to the nearest integer
    avg_balance = compute_average(balances)

    # 5. Persist the answer (in thousands) to the specified output file
    with open(args.output, "w") as f:
        f.write(str(avg_balance))

if __name__ == "__main__":
    main()