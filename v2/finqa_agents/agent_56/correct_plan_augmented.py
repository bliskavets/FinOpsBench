import argparse
from tools_augmented import (
    list_subcategories_for_category,
    get_income_category_id,
    get_income_amount,
    sum_numbers,
)

"""correct_plan_augmented.py

Reference implementation that follows the *intended* multi-hop
reasoning path using the richer, augmented toolkit.
Steps it performs:

1. Discover which sub-categories exist for the broad bucket
   "noninterest" (so the code does **not** hard-code the string
   "total").
2. Select the sub-category named "total" (this is where the target
   amounts live).  If it is not present an error is raised – signalling
   the DB was built incorrectly.
3. Resolve the surrogate key (category_id) for the chosen pair
   ("noninterest", "total").
4. Retrieve the two yearly figures (2013 & 2012) separately.
5. Add them together via the provided arithmetic helper tool.
6. Persist the final answer to the requested output path.

The resulting value – 558 – is the ground-truth answer in millions of
USD.
"""

TARGET_YEARS = [2013, 2012]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Discover all subcategories under the umbrella "noninterest"
    subcats = list_subcategories_for_category("noninterest")
    if "total" not in subcats:
        raise ValueError("Expected subcategory 'total' not found for 'noninterest'.")

    # 2. Resolve the category_id for (noninterest, total)
    cat_id = get_income_category_id("noninterest", "total")

    # 3. Fetch individual amounts for each target fiscal year
    amounts = [get_income_amount(cat_id, yr) for yr in TARGET_YEARS]

    # 4. Combine via helper tool (enforces an extra hop)
    total_amount = sum_numbers(amounts)

    # 5. Persist as plain text
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_amount))


if __name__ == "__main__":
    main()
