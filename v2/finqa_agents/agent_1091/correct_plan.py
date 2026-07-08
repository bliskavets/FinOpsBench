import argparse

# Import the high-level tools that an agent will also have access to
from tools import (
    get_cash_equivalents_balance,
    calculate_percentage_change,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Fetch the two yearly balances via the database abstraction
    # ------------------------------------------------------------------
    balance_2013 = get_cash_equivalents_balance(2013)
    balance_2012 = get_cash_equivalents_balance(2012)

    # ------------------------------------------------------------------
    # Step-2  Compute the percentage growth (can be negative)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(balance_2013, balance_2012)

    # ------------------------------------------------------------------
    # Step-3  Convert the numeric percentage into the requested string form
    # ------------------------------------------------------------------
    answer = format_as_percentage(pct_change, decimals=1)

    # ------------------------------------------------------------------
    # Step-4  Persist the answer so that the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
