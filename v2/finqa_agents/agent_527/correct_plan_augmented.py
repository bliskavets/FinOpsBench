import argparse
from tools_augmented import (
    fetch_bank_id,
    fetch_deposit_type_id,
    fetch_deposit_balance_million,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: resolve the surrogate keys we need for later queries
    # ------------------------------------------------------------------
    bank_id = fetch_bank_id("State Street Corporation")
    dep_type_id = fetch_deposit_type_id("client deposits")

    # ------------------------------------------------------------------
    # Step-2: obtain the two raw balances (in millions USD)
    # ------------------------------------------------------------------
    balance_2018 = fetch_deposit_balance_million(bank_id, dep_type_id, 2018)
    balance_2017 = fetch_deposit_balance_million(bank_id, dep_type_id, 2017)

    # ------------------------------------------------------------------
    # Step-3: convert the two numbers into a percentage change
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(balance_2018, balance_2017)

    # ------------------------------------------------------------------
    # Step-4: format & persist the answer expected by the evaluation harness
    # ------------------------------------------------------------------
    answer = f"{pct_change}%"
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
