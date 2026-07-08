import argparse

from tools import (
    get_year_end_unrecognized_tax_benefit_balance,
    calculate_difference,
)

def main():
    parser = argparse.ArgumentParser(description="Compute net change in unrecognized tax benefits from 2015 to 2016.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    # Optional arg to point to a different DB, mainly for testing flexibility
    parser.add_argument("--db_path", default=None, help="Path to the synthetic SQLite DB (optional)")
    args = parser.parse_args()

    # 1. Fetch year-end balances for 2016 and 2015 (in millions)
    bal_2016 = get_year_end_unrecognized_tax_benefit_balance(2016, db_path=args.db_path)
    bal_2015 = get_year_end_unrecognized_tax_benefit_balance(2015, db_path=args.db_path)

    # 2. Compute the net change (2016 minus 2015)
    net_change = calculate_difference(bal_2016, bal_2015)

    # 3. Persist the answer as a plain string
    with open(args.output, "w") as fh:
        fh.write(str(net_change))

if __name__ == "__main__":
    main()
