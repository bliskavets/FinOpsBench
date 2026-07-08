import argparse
from typing import List

# Import ONLY the exposed, high-level tools – no raw SQL
from tools_augmented import (
    list_loc_categories,
    get_years_for_category,
    get_loc_secured_percentage,
    calculate_average,
)

"""
correct_plan_augmented.py
=========================
This script demonstrates a *deterministic* (non-agent) solution path through
THE AUGMENTED TOOL SET to answer the question:
    "What was the average securitisation rate of standby letters of credit as
     of December 2008 and 2007?"

The agent, if it followed this logic, would need to:
1. Discover that an LOC category called "standby" exists.
2. Learn which fiscal years have data for that category.
3. Pull the secured-percentage for the two target years (2008 and 2007).
4. Compute the arithmetic mean and format it as a whole-percent string.

The code below follows exactly that recipe, relying solely on tools provided
in `tools_augmented.py` – *no direct database queries are performed*.
"""

TARGET_CATEGORY = "standby"
TARGET_YEARS = {2008, 2007}


def fetch_percentages_for_years(category: str, years: List[int]) -> List[int]:
    """Helper that returns secured-percentages for *category* restricted to
    *years* present in `TARGET_YEARS`, preserving order of input list.
    """
    values = []
    for yr in years:
        if yr in TARGET_YEARS:
            values.append(get_loc_secured_percentage(category, yr))
    # basic sanity-check – we expect exactly two entries
    if len(values) != len(TARGET_YEARS):
        missing = TARGET_YEARS.difference(years)
        raise ValueError(f"Missing data for years: {missing}")
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where answer is written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – identify available LOC categories
    # ------------------------------------------------------------------
    categories = list_loc_categories()
    if TARGET_CATEGORY not in categories:
        raise RuntimeError(f"Category '{TARGET_CATEGORY}' not found in DB – categories present: {categories}")

    # ------------------------------------------------------------------
    # Step 2 – find which fiscal years have security data for that category
    # ------------------------------------------------------------------
    years_desc = get_years_for_category(TARGET_CATEGORY, ascending=False)  # e.g. [2009, 2008, 2007, 2006]

    # ------------------------------------------------------------------
    # Step 3 – fetch the secured-percentage figures for 2008 and 2007
    # ------------------------------------------------------------------
    percentages = fetch_percentages_for_years(TARGET_CATEGORY, years_desc)

    # ------------------------------------------------------------------
    # Step 4 – compute arithmetic mean
    # ------------------------------------------------------------------
    avg_value = calculate_average(percentages)

    # Round to nearest integer and append the percentage sign so that the
    # answer format exactly matches the evaluation expectation.
    answer = f"{round(avg_value)}%"  # Expected: "68%"

    # ------------------------------------------------------------------
    # Step 5 – persist result
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
