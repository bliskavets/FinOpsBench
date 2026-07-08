import argparse

# Tools from the augmented tool layer.
from tools_augmented import (
    list_expense_categories,
    get_expense_category_id,
    list_years_with_expense,
    get_expense_amount,
    calculate_percent_increase,
)


###############################################################################
# Correct plan (augmented environment)
###############################################################################
# The reasoning sequence mirrors how a diligent analyst might proceed when
# presented only with the tools, *not* with insider knowledge of table names
# or primary-key values.  Each step is intentionally explicit so that an agent
# observing this workflow could reproduce the answer via multiple tool calls.
#
# 1️⃣  Discover the canonical spelling of the category that contains rent.
# 2️⃣  Convert that human-readable name to its numeric primary-key (category_id).
# 3️⃣  Ask which fiscal years have data for this category (sanity check & demo).
# 4️⃣  Pull the 2012 and 2013 expense amounts.
# 5️⃣  Compute the percent increase and format it to a single decimal place.
###############################################################################

def derive_rent_expense_percent_increase() -> str:
    """Return the YoY percent change in rent expense (2012 → 2013) formatted."""
    # 1️⃣  Locate the rent-expense category name programmatically.
    categories = list_expense_categories()  # e.g., ['Advertising Expense', 'Rent Expense', ...]
    try:
        rent_name = next(name for name in categories if "rent" in name.lower())
    except StopIteration:
        raise RuntimeError("Could not find a category containing the word 'rent'.")

    # 2️⃣  Resolve the category id so we can query numeric figures.
    rent_cat_id = get_expense_category_id(rent_name)

    # 3️⃣  Verify we indeed have the necessary years (defensive programming).
    years_available = list_years_with_expense(rent_cat_id)
    if 2012 not in years_available or 2013 not in years_available:
        raise RuntimeError("Missing required fiscal years for rent expense data.")

    # 4️⃣  Retrieve the underlying dollar amounts (in millions).
    expense_2012 = get_expense_amount(rent_cat_id, 2012)
    expense_2013 = get_expense_amount(rent_cat_id, 2013)

    # 5️⃣  Compute YoY percent increase.
    pct_increase = calculate_percent_increase(expense_2012, expense_2013)

    # 6️⃣  Format with one decimal place, matching common disclosure style.
    return f"{pct_increase:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percent increase in rent expense from 2012 to 2013 (augmented env).")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = derive_rent_expense_percent_increase()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
