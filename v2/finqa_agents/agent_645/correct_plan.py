import argparse
import os
from tools import fetch_balance_for_year, compute_average

# We will assume the contract type name exactly as stored in the DB
CONTRACT_TYPE = "interest rate swaps"
YEARS_NEEDED = [2009, 2008]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Fetch the two balances via the high-level helper tools.
    # ------------------------------------------------------------------
    balances = [
        fetch_balance_for_year(CONTRACT_TYPE, yr) for yr in YEARS_NEEDED
    ]

    # ------------------------------------------------------------------
    # Compute the arithmetic average using the helper tool.
    # ------------------------------------------------------------------
    avg_balance = compute_average(balances)

    # ------------------------------------------------------------------
    # Persist the answer exactly as a string.
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(args.output), exist_ok=True) if os.path.dirname(args.output) else None
    with open(args.output, "w") as f:
        # The expected answer format is a plain string representation of the number
        f.write(str(avg_balance))


if __name__ == "__main__":
    main()