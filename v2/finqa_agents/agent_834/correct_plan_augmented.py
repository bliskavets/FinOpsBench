import argparse
import re

from tools_augmented import (
    get_recurring_categories,
    get_amount_for_category,
    get_total_recurring_expenditure_for_year,
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _find_leasing_category_name(categories):
    """Return the category from *categories* that refers to recurring leasing
    costs.  The augmented DB stores the exact label
    "recurring leasing costs", but we do not rely on that knowledge and look
    for a name that contains the words *leasing* and *cost* (case-insensitive)
    so the logic is a bit more generic.
    """
    pattern = re.compile(r"leasing.*cost", re.IGNORECASE)
    for cat in categories:
        if pattern.search(cat):
            return cat
    raise ValueError("Could not identify the recurring leasing costs category")


def calculate_leasing_share(year: int) -> str:
    """Compute the percentage share of recurring leasing costs in total
    recurring capital expenditures for *year*.
    Returns a string formatted with one decimal place followed by the percent
    sign, e.g. "37.5%".
    """
    # 1. Retrieve all recurring categories that exist in the DB.
    rec_cats = get_recurring_categories()

    # 2. Identify which one corresponds to leasing costs.
    leasing_cat = _find_leasing_category_name(rec_cats)

    # 3. Get the dollar amount for that category in the selected year.
    leasing_amount = get_amount_for_category(year, leasing_cat)

    # 4. Get the total of all recurring expenditures for the same year.
    total_recurring = get_total_recurring_expenditure_for_year(year)

    if total_recurring == 0:
        raise ZeroDivisionError("Total recurring capital expenditures is zero – cannot compute share.")

    percent = round(leasing_amount / total_recurring * 100, 1)
    return f"{percent}%"


def main(output_path: str, year: int = 2007):
    answer = calculate_leasing_share(year)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute leasing-cost share using augmented toolset.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    parser.add_argument("--year", type=int, default=2007, help="Fiscal year to analyse (default: 2007)")
    args = parser.parse_args()

    main(args.output, args.year)
