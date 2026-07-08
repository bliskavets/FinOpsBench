import argparse

from tools_augmented import (
    calculate_net_rental_expense,
    calculate_percentage_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Retrieve each year’s *net* rental expense via helper tools
    # --------------------------------------------------------------
    expense_2003 = calculate_net_rental_expense(2003)
    expense_2004 = calculate_net_rental_expense(2004)

    # --------------------------------------------------------------
    # 2. Compute the percentage change (2003 → 2004)
    # --------------------------------------------------------------
    pct_change = calculate_percentage_change(expense_2003, expense_2004)

    # --------------------------------------------------------------
    # 3. Convert numeric result to the required string representation
    # --------------------------------------------------------------
    answer = format_percentage(pct_change, decimals=0)

    # --------------------------------------------------------------
    # 4. Persist answer for the evaluation harness
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
