import argparse

# Import the abstraction layer (tools) that hides direct DB access
from tools import get_equity_balance, compute_percentage_change


TARGET_ITEM = "common shareholders 2019 equity"
NEW_YEAR = 2014
OLD_YEAR = 2013


def main(output_path: str):
    """Derive and store the requested percentage change using the exposed tools."""
    # 1. Fetch the required numeric balances for the two years
    balance_new = get_equity_balance(TARGET_ITEM, NEW_YEAR)
    balance_old = get_equity_balance(TARGET_ITEM, OLD_YEAR)

    # 2. Compute formatted percentage change (e.g., "3.3%")
    answer = compute_percentage_change(balance_new, balance_old, decimals=1)

    # 3. Persist the answer so that the evaluation harness can read it later
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change for common shareholders' 2019 equity between 2013 and 2014.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
