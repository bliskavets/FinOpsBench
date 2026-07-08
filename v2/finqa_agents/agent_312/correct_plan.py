import argparse
from tools import fetch_year_end_balance, calculate_percentage_increase, format_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1. Retrieve year-end balances for the two comparison years
    balance_2009 = fetch_year_end_balance(2009)
    balance_2010 = fetch_year_end_balance(2010)

    # 2. Compute the percentage increase
    pct_increase = calculate_percentage_increase(balance_2009, balance_2010, precision=4)

    # 3. Render as a nicely formatted percentage string with two decimals
    answer = format_percentage(pct_increase, decimals=2)

    # 4. Persist answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()