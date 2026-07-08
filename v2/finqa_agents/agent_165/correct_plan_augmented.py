import argparse

from tools_augmented import (
    aggregate_interest_expense_for_year,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage change in Ball Corp interest expense from 2005 to 2006 using augmented tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written."
    )
    args = parser.parse_args()

    # ────────────────────────────────────────────────────────────────────────────
    # 1. Retrieve annual interest‐expense figures by aggregating quarterly data.
    # ────────────────────────────────────────────────────────────────────────────
    expense_2005 = aggregate_interest_expense_for_year(2005)
    expense_2006 = aggregate_interest_expense_for_year(2006)

    # ────────────────────────────────────────────────────────────────────────────
    # 2. Calculate the percentage change from 2005 → 2006.
    # ────────────────────────────────────────────────────────────────────────────
    pct_change = calculate_percentage_change(expense_2005, expense_2006)

    # ────────────────────────────────────────────────────────────────────────────
    # 3. Format the answer with one decimal place and a percent sign.
    # ────────────────────────────────────────────────────────────────────────────
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
