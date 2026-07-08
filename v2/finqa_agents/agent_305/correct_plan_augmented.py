import argparse
import sys

from tools_augmented import (
    get_primary_liquidity_category,
    list_items_for_category,
    get_years_with_data,
    get_amount_for_item_year,
    compute_percentage,
)


def pick_best_liquidity_item(candidates):
    """Heuristic: prefer the item whose name simultaneously contains
    the words "cash" *and* "equivalents" because that most closely
    matches traditional liquidity definitions.
    Fallback: return the first candidate in alphabetical order.
    """
    for item in candidates:
        lowered = item.lower()
        if "cash" in lowered and "equivalents" in lowered:
            return item
    # Fallback – deterministic ordering
    return sorted(candidates)[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2013 vs 2012 liquidity percentage using the augmented tools set."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – identify the category that groups liquidity items
    # ------------------------------------------------------------------
    liquidity_category = get_primary_liquidity_category()

    # ------------------------------------------------------------------
    # Step 2 – enumerate items that fall under that category
    # ------------------------------------------------------------------
    liquidity_items = list_items_for_category(liquidity_category)
    if not liquidity_items:
        raise RuntimeError("No liquidity-designated items found in DB; cannot proceed.")

    # ------------------------------------------------------------------
    # Step 3 – pick the most appropriate item for cash & equivalents
    # ------------------------------------------------------------------
    target_item = pick_best_liquidity_item(liquidity_items)

    # ------------------------------------------------------------------
    # Step 4 – verify that both required years are present for the item
    # ------------------------------------------------------------------
    available_years = get_years_with_data(target_item)
    if not (2012 in available_years and 2013 in available_years):
        raise RuntimeError(
            f"Selected item '{target_item}' lacks data for 2012 and/or 2013 (available years: {available_years})."
        )

    # ------------------------------------------------------------------
    # Step 5 – obtain the numeric values for the two years
    # ------------------------------------------------------------------
    amount_2012 = get_amount_for_item_year(target_item, 2012)
    amount_2013 = get_amount_for_item_year(target_item, 2013)

    # ------------------------------------------------------------------
    # Step 6 – compute the percentage that 2013 represents of 2012
    # ------------------------------------------------------------------
    percentage = compute_percentage(amount_2013, amount_2012)

    # ------------------------------------------------------------------
    # Step 7 – write out the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(percentage)


if __name__ == "__main__":
    main()
