import argparse
from typing import List

from tools_augmented import (
    list_financial_categories,
    list_revenue_items_in_category,
    get_amount_of_revenue_item,
    get_item_percentage_in_category,
    convert_to_billions,
)

# ---------------------------------------------------------------------------
# Constants that define our reasoning path
# ---------------------------------------------------------------------------

CATEGORY_OF_INTEREST = "Total Premiums & ASO Fees"
REFERENCE_ITEM = "Tricare Administrative Services Fees"


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def derive_total_premiums_and_aso() -> float:
    """Infer *Total Premiums & ASO Fees* in billions of USD.

    Strategy (multi-hop):
    1. Discover the category name by browsing all categories.
    2. Enumerate the revenue items that belong to that category.
    3. Select a reference item whose percentage disclosure is small but
       explicitly given (here: *Tricare Administrative Services Fees*).
    4. Fetch (amount, unit) for that item.
    5. Fetch the percentage that item represents of the category.
    6. Convert the amount to billions and scale it up to 100 %.
    """

    # 1) Ensure the category we need actually exists (exploratory step).
    categories: List[str] = list_financial_categories()
    if CATEGORY_OF_INTEREST not in categories:
        raise RuntimeError(f"Category {CATEGORY_OF_INTEREST!r} not found in DB. Available: {categories}")

    # 2) Retrieve all items under that category (exploratory step again).
    items_in_cat: List[str] = list_revenue_items_in_category(CATEGORY_OF_INTEREST)
    if REFERENCE_ITEM not in items_in_cat:
        raise RuntimeError(
            f"Reference item {REFERENCE_ITEM!r} not present in category {CATEGORY_OF_INTEREST!r}."
        )

    # 3) Amount & unit for the reference item.
    amount, unit = get_amount_of_revenue_item(REFERENCE_ITEM)  # e.g. 50.1, "million"

    # 4) Percentage that the item represents in the category.
    pct_of_total = get_item_percentage_in_category(REFERENCE_ITEM, CATEGORY_OF_INTEREST)  # e.g. 0.4

    # 5) Convert to billions so our final answer is conveniently in billions.
    amount_bil = convert_to_billions(amount, unit)

    # 6) Scale up.
    total_bil = amount_bil / (pct_of_total / 100.0)
    return total_bil


# ---------------------------------------------------------------------------
# CLI helper
# ---------------------------------------------------------------------------

def main(output_path: str):
    total_bil = derive_total_premiums_and_aso()

    # Format as string with up to 3 decimals (strip trailing zeros/dot)
    formatted = f"{total_bil:.3f}".rstrip("0").rstrip(".")

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(formatted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer to.")
    args = parser.parse_args()

    main(args.output)
