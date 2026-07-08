import argparse
from tools import get_net_revenue_amount, compute_percentage_change


def main():
    """Derive the required percentage change using the public tools layer."""
    parser = argparse.ArgumentParser(description="Execute the reference solution for the scenario.")
    parser.add_argument("--output", required=True, help="Path to write the final answer string.")
    parser.add_argument("--db_path", default="synthetic_finance.db", help="Optional override for the SQLite DB path.")
    args = parser.parse_args()

    # 1. Retrieve the two net-revenue figures via the database-aware tool.
    rev_2016 = get_net_revenue_amount(2016, db_path=args.db_path)
    rev_2017 = get_net_revenue_amount(2017, db_path=args.db_path)

    # 2. Compute the percentage change via the helper tool.
    percent_change = compute_percentage_change(rev_2016, rev_2017)

    # 3. Format with one decimal place followed by a percent sign, e.g., "2.3%".
    answer = f"{percent_change:.1f}%"

    # 4. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
