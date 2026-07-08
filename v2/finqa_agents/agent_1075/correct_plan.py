import argparse
import os
from tools import (
    list_years_with_rental_expense,
    get_rental_expense,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage change in LKQ's rental expense from 2006 to 2007 by composing tools."
    )
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Sanity-check that both target years are present in the DB.
    # ------------------------------------------------------------------
    years = set(list_years_with_rental_expense())
    required_years = {2006, 2007}
    missing = required_years - years
    if missing:
        raise RuntimeError(f"Database is missing rental-expense figures for: {sorted(missing)}")

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve the individual rental-expense amounts.
    # ------------------------------------------------------------------
    expense_2006 = get_rental_expense(2006)
    expense_2007 = get_rental_expense(2007)

    # ------------------------------------------------------------------
    # 3️⃣  Compute the percentage change (old → new).
    # ------------------------------------------------------------------
    answer = compute_percentage_change(expense_2006, expense_2007, as_string=True)

    # ------------------------------------------------------------------
    # 4️⃣  Persist the answer for the grading harness.
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
