import argparse
from tools import (
    get_net_cash_from_operating_activities,
    calculate_percentage_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    parser.add_argument("--db", default="synthetic_finance.db", help="Path to the SQLite database")
    args = parser.parse_args()

    # Step 1: Retrieve the raw cash-flow figures (in millions)
    cash_2011 = get_net_cash_from_operating_activities(2011, db_path=args.db)
    cash_2012 = get_net_cash_from_operating_activities(2012, db_path=args.db)

    # Step 2: Compute the percentage change from 2011 to 2012
    pct_change = calculate_percentage_change(cash_2011, cash_2012, decimals=0)

    # Step 3: Convert to the human-readable representation expected by the question
    answer = format_percentage(pct_change)

    # Step 4: Persist the result so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()