import argparse
from tools_augmented import (
    find_category_ids_by_keyword,
    get_expense_amount,
    sum_amounts,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored"
    )
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step-1: Identify all category IDs related to "Rent Expense".
    # --------------------------------------------------------------
    rent_cat_ids = find_category_ids_by_keyword("rent expense")
    if not rent_cat_ids:
        raise RuntimeError("No rent-expense categories found; cannot proceed.")

    # --------------------------------------------------------------
    # Step-2: Retrieve each component amount for 2014 and 2015 and
    #         aggregate them to obtain the totals for the years.
    # --------------------------------------------------------------
    amounts_2014 = [get_expense_amount(2014, cid) for cid in rent_cat_ids]
    amounts_2015 = [get_expense_amount(2015, cid) for cid in rent_cat_ids]

    total_2014 = sum_amounts(amounts_2014)
    total_2015 = sum_amounts(amounts_2015)

    # --------------------------------------------------------------
    # Step-3: Compute percentage change year-over-year.
    # --------------------------------------------------------------
    pct_change_raw = calculate_percentage_change(total_2014, total_2015)
    pct_change = int(round(pct_change_raw))  # round to nearest whole number

    final_answer = f"{pct_change}%"

    # --------------------------------------------------------------
    # Step-4: Persist answer for test harness.
    # --------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
