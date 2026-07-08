import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_years_between,
    list_active_division_ids,
    get_expense_category_id,
    get_expense_amount,
    compute_total_amount,
)


def compute_yearly_depreciation_totals(years: List[int]) -> List[int]:
    """Return the *total* company-wide depreciation expense for each year.

    For every year we:
      1. iterate over all *active* divisions,
      2. fetch the depreciation expense amount for that (division, year),
      3. sum across divisions.
    The resulting list preserves the order of *years* as supplied.
    """
    # Identify the ID representing the Depreciation category once.
    depreciation_cat_id = get_expense_category_id("Depreciation")

    active_divisions = list_active_division_ids()

    yearly_totals: List[int] = []
    for yr in years:
        per_division_amts = [
            get_expense_amount(div_id, depreciation_cat_id, yr) for div_id in active_divisions
        ]
        yearly_total = compute_total_amount(per_division_amts)
        yearly_totals.append(yearly_total)

    return yearly_totals


def main():
    parser = argparse.ArgumentParser(description="Compute change in accumulated depreciation (augmented DB).")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # 1. Determine the fiscal years under consideration (2013–2015 inclusive).
    years: List[int] = list_years_between(2013, 2015)

    # 2. Compute company-wide depreciation totals for each year.
    yearly_depr_totals = compute_yearly_depreciation_totals(years)

    # 3. The change in accumulated depreciation over the window is the sum
    #    of these yearly expenses.
    accumulated_change = compute_total_amount(yearly_depr_totals)

    # 4. Persist answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(accumulated_change))


if __name__ == "__main__":
    main()
