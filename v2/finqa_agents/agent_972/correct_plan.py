import argparse

from tools import (
    get_rental_expense,
    calculate_percentage_change,
    format_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the underlying data via domain-specific tools
    # ------------------------------------------------------------------
    expense_2003 = get_rental_expense(2003)
    expense_2004 = get_rental_expense(2004)

    # ------------------------------------------------------------------
    # Step-2: Compute the percentage change (2003 ➜ 2004)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(expense_2003, expense_2004)

    # ------------------------------------------------------------------
    # Step-3: Convert numeric result to the required string representation
    # ------------------------------------------------------------------
    answer = format_percentage(pct_change, rounding=0)

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
