import argparse
from tools import fetch_valuation_allowance_balance, compute_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute the % change in valuation allowance from 2011 to 2012.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve balances for the two years via the provided tools
    balance_2011 = fetch_valuation_allowance_balance(2011)
    balance_2012 = fetch_valuation_allowance_balance(2012)

    # Step 2: Compute the percentage change using the utility tool
    pct_change = compute_percentage_change(balance_2011, balance_2012)

    # Step 3: Format the answer to one decimal place, preserving sign
    answer = f"{pct_change:.1f}%"
    if not answer.startswith("-") and pct_change < 0:
        answer = "-" + answer

    # Step 4: Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
