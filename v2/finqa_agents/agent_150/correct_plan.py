import argparse
from tools import get_money_pool_balance, cash_flow_effect_from_balance_change

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Retrieve the relevant money-pool balances (in thousands) for the two years
    bal_2015 = get_money_pool_balance(2015)
    bal_2016 = get_money_pool_balance(2016)

    if bal_2015 is None or bal_2016 is None:
        raise ValueError("Required year not found in the synthetic database.")

    # 2. Compute the cash-flow effect using the utility tool that encapsulates the accounting logic
    cash_flow_effect_thousands = cash_flow_effect_from_balance_change(bal_2015, bal_2016)

    # 3. Persist the answer (already an int) as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(cash_flow_effect_thousands))

if __name__ == "__main__":
    main()