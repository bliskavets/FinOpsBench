import argparse

from tools_augmented import (
    list_all_categories,
    get_category_id,
    get_expense_amount,
    calculate_percentage_change,
)


def find_gna_category_name() -> str:
    """Locate the exact stored name for the G&A category.

    The augmented database may contain the category under a slightly different
    capitalisation or naming convention.  We therefore enumerate all category
    names and pick the one that *contains* the canonical clue string
    "general and administrative" (case-insensitive).
    """
    target_substr = "general and administrative"
    for name in list_all_categories():
        if target_substr in name.lower():
            return name
    raise RuntimeError("Failed to locate the General & Administrative category in database.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute % change in General & Administrative expenses from 2011 to 2012 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1️⃣ Resolve the category name and its internal ID.
    gna_name = find_gna_category_name()
    gna_id = get_category_id(gna_name)

    # 2️⃣ Fetch raw expense amounts for the two target years.
    expense_2011 = get_expense_amount(gna_id, 2011)
    expense_2012 = get_expense_amount(gna_id, 2012)

    # 3️⃣ Calculate the percentage change.
    pct_change = calculate_percentage_change(expense_2011, expense_2012)

    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()