import argparse

# Import tools from tools.py
from tools import get_balance_2009, get_balance_2008, subtract


def main():
    parser = argparse.ArgumentParser(description="Compute net change in AOCI balance from 2008 to 2009 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored.")
    args = parser.parse_args()

    contract_type = "interest rate swaps"  # The derivative category we are analysing

    # Step 1: Retrieve individual year-end balances via the database abstraction tools
    balance_2009 = get_balance_2009(contract_type)
    balance_2008 = get_balance_2008(contract_type)

    # Step 2: Compute the net change (2009 minus 2008)
    net_change = subtract(balance_2009, balance_2008)

    # Step 3: Persist the result
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
