import argparse
from tools import get_interest_expense, calculate_percentage_growth


def main():
    parser = argparse.ArgumentParser(description="Compute Schlumberger interest-expense growth 2010→2011 using domain tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Fetch raw data through the abstraction tools.
    expense_2010 = get_interest_expense(2010)
    expense_2011 = get_interest_expense(2011)

    # Step 2: Compute growth percentage via helper tool.
    growth_rate = calculate_percentage_growth(expense_2010, expense_2011)

    # Step 3: Persist the answer so the evaluator can compare.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(growth_rate)


if __name__ == "__main__":
    main()
