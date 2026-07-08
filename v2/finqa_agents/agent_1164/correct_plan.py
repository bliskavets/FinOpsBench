import argparse
import sys
from typing import List

# Import the public-facing tools that an agent would also have access to
from tools import (
    list_reorg_item_categories,
    get_amount_for_category,
    compute_percentage_change,
)


def _find_target_category(candidates: List[str]) -> str:
    """Return the category string that refers to aircraft & facility financing
    renegotiations / rejections.  This helper just performs a simple substring
    match so that we do *not* hard-code the full name in the script.  If no
    match is found, an exception is raised.
    """
    key_terms = [
        "aircraft",
        "facility",
        "financing",
        "renegotiations",
        "rejections",
    ]
    for cat in candidates:
        lowered = cat.lower()
        # We consider it a match only if *all* key terms are present so that
        # we do not accidently pick another row.
        if all(term in lowered for term in key_terms):
            return cat
    raise ValueError("Target category for aircraft & facility financing not found in DB")


def main():
    parser = argparse.ArgumentParser(description="Compute the % decrease for the target category")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # 1. Discover available categories for 2013 (or 2012 – both years contain
    #    the needed row).  This simulates an agent exploring the DB.
    categories_2013 = list_reorg_item_categories(2013)

    # 2. Identify the exact category name that matches our description.
    target_category = _find_target_category(categories_2013)

    # 3. Retrieve the numeric amounts for both years via the granular tool.
    amount_2013 = get_amount_for_category(2013, target_category)
    amount_2012 = get_amount_for_category(2012, target_category)

    # 4. Compute the percentage change (2013 vs 2012) and format the result.
    answer = compute_percentage_change(amount_2013, amount_2012, precision=1)

    # 5. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
