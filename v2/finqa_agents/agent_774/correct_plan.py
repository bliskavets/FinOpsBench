import argparse

# Import the abstracted database access tools
from tools import (
    get_year_end_unrecognized_tax_benefit_balance,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the 2007 net change in unrecognized tax benefits.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Retrieve the required balances via the provided tools.
    # ------------------------------------------------------------
    balance_2007 = get_year_end_unrecognized_tax_benefit_balance(2007)
    balance_2006 = get_year_end_unrecognized_tax_benefit_balance(2006)

    # Net change during fiscal 2007 is the difference between the
    # ending and beginning balances.
    net_change = balance_2007 - balance_2006

    # Write the answer as a plain string (no extra formatting)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()