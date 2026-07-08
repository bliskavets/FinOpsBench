import argparse
from tools import get_interest_expense, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in interest expense from 2005 to 2006.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # Retrieve interest expense values for the two years of interest
    expense_2005 = get_interest_expense(2005)
    expense_2006 = get_interest_expense(2006)

    # Compute percentage change using the helper utility tool
    pct_change = calculate_percentage_change(expense_2005, expense_2006)

    # Format the answer to one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()