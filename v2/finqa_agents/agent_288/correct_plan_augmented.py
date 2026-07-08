import argparse
from tools_augmented import (
    list_categories,
    list_items_in_category,
    search_financial_item,
    get_item_amount,
    compute_percentage,
)


def get_purchase_consideration_items():
    """Return all canonical item names that belong to the *Purchase Consideration* category."""
    # Locate the exact category name (case-insensitive)
    for cat in list_categories():
        if cat.lower() == "purchase consideration":
            return list_items_in_category(cat)
    raise ValueError("'Purchase Consideration' category not found in DB")


def locate_numerator_item() -> str:
    """Identify the canonical item representing shares issued at the time of the true-up."""
    # First do a keyword search – should surface all candidates containing "true-up"
    candidates = search_financial_item("true-up")
    if not candidates:
        raise ValueError("No financial items containing keyword 'true-up' found.")

    # Filter candidates to those that clearly reference both "shares" and "additional purchase" words
    for cand in candidates:
        lower = cand.lower()
        if "shares" in lower and "additional" in lower:
            return cand
    # Fallback: assume the first candidate is correct if none match the stricter filter
    return candidates[0]


def locate_denominator_item() -> str:
    """Identify the canonical item representing total purchase consideration."""
    # It should live in the Purchase Consideration category and have a concise name
    for item in get_purchase_consideration_items():
        if item.lower().strip() == "total purchase consideration":
            return item
    # If not located, broaden search via keyword
    matches = search_financial_item("total purchase consideration")
    if matches:
        return matches[0]
    raise ValueError("Total purchase consideration row not found.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute portion of total purchase consideration issued at the true-up using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    num_item = locate_numerator_item()
    denom_item = locate_denominator_item()

    numerator = get_item_amount(num_item)
    denominator = get_item_amount(denom_item)

    answer = compute_percentage(numerator, denominator, decimals=1)  # "6.2%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
