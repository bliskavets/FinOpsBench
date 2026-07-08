import argparse

from tools import get_cash_balance_for_year, calculate_percent_change


def main(output_path: str):
    """Derive the percent change in cash, cash equivalents and marketable securities
    between 2005 and 2006 using the public tools.
    Steps:
    1. Obtain 2006 year-end balance.
    2. Obtain 2005 year-end balance.
    3. Feed those two numbers into the percent-change helper.
    4. Persist the formatted answer.
    """

    balance_2006 = get_cash_balance_for_year(2006)
    balance_2005 = get_cash_balance_for_year(2005)

    percent_change = calculate_percent_change(balance_2006, balance_2005, decimals=1)

    # Write result to the requested output location
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(percent_change)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percent change between 2005 and 2006 cash balances.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
