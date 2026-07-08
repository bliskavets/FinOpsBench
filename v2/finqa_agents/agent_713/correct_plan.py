import argparse
from tools import (
    get_ending_allowance_balance,
    compute_percentage_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Fetch the required data via the provided abstractions.
    # ------------------------------------------------------------------
    balance_2006 = get_ending_allowance_balance(2006)
    balance_2007 = get_ending_allowance_balance(2007)

    # ------------------------------------------------------------------
    # Step 2 – Business logic: compute the percentage change.
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(balance_2006, balance_2007)

    # ------------------------------------------------------------------
    # Step 3 – Present the result in the requested format.
    # ------------------------------------------------------------------
    answer = format_percentage(pct_change)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
