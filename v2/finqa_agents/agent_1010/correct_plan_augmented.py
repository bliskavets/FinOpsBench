import argparse
from tools_augmented import (
    get_category_id,
    get_yearly_expense,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – computes the percentage change in operating-lease rental expense from 2008 to 2009 using the provided tools.",
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer string.")
    args = parser.parse_args()

    # 1. Resolve the category id for operating-lease rental expenses
    olr_category_id = get_category_id("operating_lease_rental")

    # 2. Fetch the two expense figures (in million USD)
    expense_2008 = get_yearly_expense(2008, olr_category_id)
    expense_2009 = get_yearly_expense(2009, olr_category_id)

    # 3. Compute percentage change 2008 → 2009
    pct_change = calculate_percentage_change(expense_2008, expense_2009)

    # 4. Round to nearest whole percent for final presentation
    answer = f"{round(pct_change):d}%"

    # 5. Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
