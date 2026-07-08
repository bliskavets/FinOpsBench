import argparse

from tools import (
    list_years_with_contribution_data,
    fetch_contribution_expense_for_year,
    compute_percentage_change,
)


def derive_answer() -> str:
    """Follow a multi-step, tool-driven path to the requested percentage change.

    1. Discover which fiscal years are present in the database so we don’t hard-code them.
    2. Pull the contribution-expense amounts for 2005 and 2006 using the dedicated accessor.
    3. Feed those amounts into the generic percentage-change helper.
    """

    # --- Step 1: explore available years -------------------------------------
    years_available = list_years_with_contribution_data()
    if 2005 not in years_available or 2006 not in years_available:
        raise ValueError("Required fiscal years (2005, 2006) not found in the database.")

    # --- Step 2: fetch the monetary figures ---------------------------------
    expense_2006 = fetch_contribution_expense_for_year(2006)
    expense_2005 = fetch_contribution_expense_for_year(2005)

    # --- Step 3: compute the percentage change ------------------------------
    answer = compute_percentage_change(expense_2006, expense_2005)
    return answer


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in 401(k) contribution expense between 2005 and 2006 using the provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
