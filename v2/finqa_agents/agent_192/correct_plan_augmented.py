import argparse
from tools_augmented import (
    list_all_categories,
    list_items_in_category,
    search_items_by_keyword,
    get_years_for_item,
    get_amount_for_item_year,
    convert_thousands_to_units,
)

TARGET_YEARS = {2013, 2014}
ITEM_KEYWORD = "foreign currency translation adjustment"
CATEGORY_KEYWORD = "Intangible"  # we know the disclosure says it is an intangible-asset line item


def locate_target_category() -> str:
    """Pick the first category name that contains *CATEGORY_KEYWORD* (case-insensitive)."""
    for cat in list_all_categories():
        if CATEGORY_KEYWORD.lower() in cat.lower():
            return cat
    raise ValueError("Could not find the expected category containing 'Intangible'.")


def locate_target_item(category_name: str) -> str:
    """Find the precise item name inside *category_name* that matches the keyword."""
    # Narrow initial search via keyword across *all* items, then confirm it is inside the category
    candidates = search_items_by_keyword("translation")  # a distinctive word in the item name
    for cand in candidates:
        if ITEM_KEYWORD in cand:
            # sanity-check it belongs to the provided category
            if cand in list_items_in_category(category_name):
                return cand
    raise ValueError("Target item not found inside the expected category.")


def fetch_relevant_amounts(item_name: str):
    """Return a dict {year: amount_thousands} restricted to TARGET_YEARS."""
    years_available = get_years_for_item(item_name)
    missing = TARGET_YEARS - set(years_available)
    if missing:
        raise ValueError(f"Database missing data for years: {missing}")

    amounts = {}
    for yr in TARGET_YEARS:
        val = get_amount_for_item_year(item_name, yr)
        if val is None:
            raise ValueError(f"No amount recorded for {item_name} in {yr}")
        amounts[yr] = val
    return amounts


def compute_range(amounts_thousands: dict) -> int:
    """Compute (max - min) expressed in **thousands** even if we convert to units internally."""
    # Step through the *convert_thousands_to_units* helper just to exercise another tool.
    unit_values = [convert_thousands_to_units(v) for v in amounts_thousands.values()]
    range_in_units = max(unit_values) - min(unit_values)
    # Convert back to thousands for the final reported figure
    return range_in_units // 1000


def main():
    parser = argparse.ArgumentParser(
        description="Compute mathematical range for foreign currency translation adjustments (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # 1. Identify the relevant category and item
    category = locate_target_category()
    item_name = locate_target_item(category)

    # 2. Fetch amounts for 2013 and 2014
    amount_dict = fetch_relevant_amounts(item_name)

    # 3. Compute the mathematical range
    value_range = compute_range(amount_dict)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(str(value_range))


if __name__ == "__main__":
    main()
