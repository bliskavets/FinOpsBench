import argparse
from tools import (
    list_capex_categories,
    filter_categories_by_keyword,
    get_capex_value,
    calculate_percentage,
)

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script demonstrates the *reference* reasoning chain that an intelligent
# agent is expected to discover when solving the task with the public tools.
# It follows a multi-hop path:
#   1. Discover which capital-expenditure categories exist for 2015.
#   2. From that list, isolate the one that talks about “investments … affiliates”.
#   3. Separately, locate the GAAP-basis total category.
#   4. Retrieve the two numeric values.
#   5. Calculate the percentage and stringify the answer.
# -----------------------------------------------------------------------------

def solve(year: int = 2015) -> str:
    # 1. Enumerate all categories that carry numeric values for the year.
    categories = list_capex_categories(year)

    # 2. Pick the *part* category → the one mentioning investments/affiliates.
    invest_cats = filter_categories_by_keyword(categories, "investments")
    # There is only one such category in our synthetic DB.
    if not invest_cats:
        raise RuntimeError("Could not locate investments category for year {}".format(year))
    invest_cat = invest_cats[0]

    # 3. Pick the *whole* category → the GAAP total.
    gaap_cats = filter_categories_by_keyword(categories, "gaap_basis")
    if not gaap_cats:
        raise RuntimeError("Could not locate GAAP basis category for year {}".format(year))
    gaap_cat = gaap_cats[0]

    # 4. Fetch the numeric values.
    part_value = get_capex_value(year, invest_cat)
    whole_value = get_capex_value(year, gaap_cat)

    # 5. Compute the percentage (rounded to two decimals) and format.
    pct = calculate_percentage(part_value, whole_value, decimals=2)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
