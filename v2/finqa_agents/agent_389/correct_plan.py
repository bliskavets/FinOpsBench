import argparse

from tools import get_general_admin_expense, calculate_percentage_change


def main():
    """Compute the percentage change in G&A expenses from 2011 to 2012."""

    parser = argparse.ArgumentParser(description="Derive the answer using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Step-1: Retrieve the needed numbers via database abstraction tools.
    expense_2011 = get_general_admin_expense(2011)
    expense_2012 = get_general_admin_expense(2012)

    # Step-2: Calculate the percentage change using the dedicated helper.
    pct_change = calculate_percentage_change(expense_2011, expense_2012)

    answer = f"{pct_change}%"

    # Persist the answer so that the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()