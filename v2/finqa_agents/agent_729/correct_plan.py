import argparse
from tools import get_dec31_allowance_balance, compute_percentage_change


def main(output_path: str):
    """Derive the percentage change in the allowance balance from 2009 to 2010
    using only the high-level tools exposed in tools.py.
    The required pathway is:
        1. Fetch 2010 year-end balance via get_dec31_allowance_balance.
        2. Fetch 2009 year-end balance via the same tool.
        3. Compute percentage change with compute_percentage_change.
        4. Format to one decimal place followed by a percent sign.
    The result is written to *output_path*.
    """
    # Step 1 & 2: obtain balances
    balance_2010 = get_dec31_allowance_balance(2010)
    balance_2009 = get_dec31_allowance_balance(2009)

    # Step 3: math
    pct_change = compute_percentage_change(balance_2010, balance_2009)

    # Step 4: formatting
    answer = f"{pct_change:.1f}%"

    # Persist the answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to compute allowance percentage change 2009→2010.")
    parser.add_argument("--output", required=True, help="Path to the output file for the final answer")
    args = parser.parse_args()
    main(args.output)