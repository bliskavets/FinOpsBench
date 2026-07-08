import argparse
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    get_available_years_for_category,
    get_yearly_expense,
    compute_percentage_change,
    format_as_percentage,
)


TARGET_CATEGORY_NAME = "rent"  # human-readable name that should exist in DB
REQUIRED_YEARS = (2010, 2011)   # we need the YoY growth 2010 → 2011


def main():
    """Compute the percentage increase in RENT expense from 2010 to 2011
    relying exclusively on the *augmented* tool interface.  The implementation
    purposefully chains several tool calls so the solution path is longer than
    strictly necessary, forcing an agent to perform multi-step reasoning:

        • Discover the available expense categories.
        • Select the one named "rent" (case-insensitive comparison).
        • Retrieve its internal ID.
        • List the fiscal years for which data exists and verify that both
          2010 and 2011 are present.
        • Fetch the yearly expense for each of those two years.
        • Compute the year-over-year percentage change.
        • Pretty-print the result with a single decimal place.
    """

    parser = argparse.ArgumentParser(
        description="Derive YoY growth in rent expense between 2010 and 2011 using augmented tools",
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Enumerate categories and locate the canonical name we care about.
    categories = list_expense_categories(only_operating=True)
    rent_name = next((c for c in categories if c.lower() == TARGET_CATEGORY_NAME), None)
    if rent_name is None:
        raise RuntimeError("Could not locate the 'rent' category in the database.")

    # 2️⃣  Resolve the category ID so that we can query numeric facts.
    rent_cat_id = get_category_id(rent_name)

    # 3️⃣  Ensure both years are available for this category.
    years_available = set(get_available_years_for_category(rent_cat_id))
    if not set(REQUIRED_YEARS).issubset(years_available):
        missing = set(REQUIRED_YEARS) - years_available
        raise RuntimeError(f"Missing expense data for years: {sorted(missing)}")

    # 4️⃣  Fetch the actual expense numbers.
    expense_2010 = get_yearly_expense(rent_cat_id, 2010)
    expense_2011 = get_yearly_expense(rent_cat_id, 2011)

    # 5️⃣  Compute the YoY percentage increase.
    pct_change = compute_percentage_change(expense_2010, expense_2011)

    # 6️⃣  Format as a percentage string.
    answer = format_as_percentage(pct_change, decimals=1)

    # Persist the result for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
