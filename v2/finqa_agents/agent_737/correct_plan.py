import argparse

from tools import get_year_end_balance, calculate_percentage_change


def solve() -> str:
    """Compute the percentage change in the balance of redeemable non-controlling
    interests from 2010 to 2011 using provided tools.

    Returns
    -------
    str
        Percentage change formatted with one decimal place and a trailing
        percent sign, e.g. "3.2%".
    """
    # Step 1: fetch balances for 2010 and 2011 (in millions of USD)
    balance_2010 = get_year_end_balance(2010)
    balance_2011 = get_year_end_balance(2011)

    # Step 2: calculate the percentage change
    pct_change = calculate_percentage_change(balance_2010, balance_2011)

    # Step 3: format to one decimal place followed by "%" as in the sample answer
    return f"{pct_change:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change for NCI balances.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w") as f:
        f.write(answer)

    # Also print to stdout for convenience when running manually
    print(answer)


if __name__ == "__main__":
    main()