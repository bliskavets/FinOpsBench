import argparse
from tools_augmented import (
    list_available_regions,
    get_amount_by_category_year_region,
)

"""
correct_plan_augmented.py
-------------------------
Reference solution that operates **only through the public tools in
*tools_augmented.py*.  In order to mimic a realistic multi-step reasoning
process, we intentionally avoid the convenience function
`get_total_compensation_for_category_year` and instead:

1. Discover every geographic region via `list_available_regions()`.
2. For each target year (2007 and 2008) iterate over every region and
   obtain the granular RSU amount with
   `get_amount_by_category_year_region(...)`.
3. Aggregate the per-region numbers to annual totals.
4. Compute the change (2008 – 2007) in millions of USD.
5. Write the result as a string to the file given by `--output`.
"""

CATEGORY = "rsus"
YEARS = [2007, 2008]


def compute_total_for_year(year: int) -> int:
    """Sum RSU amounts across all regions for the given *year*."""
    total = 0
    for region in list_available_regions():
        amt = get_amount_by_category_year_region(CATEGORY, year, region)
        total += amt
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    totals = {yr: compute_total_for_year(yr) for yr in YEARS}
    change_millions = totals[2008] - totals[2007]

    with open(args.output, "w") as f:
        f.write(str(change_millions))


if __name__ == "__main__":
    main()
