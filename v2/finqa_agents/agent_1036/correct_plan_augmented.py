import argparse
from tools_augmented import (
    list_all_years,
    find_latest_year,
    has_expense,
    get_year_id,
    get_category_id,
    get_expense_amount_by_ids,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan for the *augmented* environment
# ---------------------------------------------------------------------------
# The latest fiscal year in the DB (2016) does *not* contain both FDIC and
# legal expenses.  Hence the solver must dynamically search backwards until it
# finds the most-recent year that contains BOTH categories.  Once that year is
# identified we fetch the two amounts and compute FDIC as a percent of Legal.
# ---------------------------------------------------------------------------

def pick_latest_complete_year() -> int:
    """Return the most recent fiscal year that has BOTH FDIC & legal expenses."""
    years = list_all_years()
    # Work from newest to oldest
    for yr in sorted(years, reverse=True):
        if has_expense(yr, "fdic expense") and has_expense(yr, "legal expense"):
            return yr
    raise RuntimeError("No fiscal year contains both FDIC and legal expenses")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1️⃣ Identify the appropriate fiscal year
    target_year = pick_latest_complete_year()

    # 2️⃣ Translate business keys → surrogate keys
    y_id = get_year_id(target_year)
    fdic_cat_id = get_category_id("fdic expense")
    legal_cat_id = get_category_id("legal expense")

    # 3️⃣ Retrieve the amounts (in USD millions)
    fdic_amt = get_expense_amount_by_ids(y_id, fdic_cat_id)
    legal_amt = get_expense_amount_by_ids(y_id, legal_cat_id)

    # 4️⃣ Compute percentage
    answer = calculate_percentage(fdic_amt, legal_amt)

    # 5️⃣ Persist
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()