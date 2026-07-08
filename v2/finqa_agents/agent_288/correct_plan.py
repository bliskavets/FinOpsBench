import argparse
from tools import (
    list_purchase_consideration_items,
    find_items_containing,
    get_amount_millions,
    calculate_percentage,
)


def locate_denominator_item() -> str:
    """Return the exact item name for the total purchase consideration row."""
    for item in list_purchase_consideration_items():
        if item.lower().strip() == "total purchase consideration":
            return item
    raise ValueError("Could not locate the 'Total purchase consideration' row in DB.")


def locate_numerator_item() -> str:
    """Return the exact item name that corresponds to shares issued at the true-up."""
    candidates = find_items_containing("true-up")
    if not candidates:
        raise ValueError("No item containing 'true-up' found in DB.")
    # If multiple rows matched, pick the first one whose wording explicitly mentions
    # both 'shares' and 'additional purchase consideration'.
    for cand in candidates:
        lower = cand.lower()
        if "shares" in lower and "additional" in lower:
            return cand
    # fall back to first candidate
    return candidates[0]


def main():
    parser = argparse.ArgumentParser(description="Compute required percentage using tools only")
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Identify the relevant database rows via the abstraction tools
    denom_item = locate_denominator_item()
    num_item = locate_numerator_item()

    denominator = get_amount_millions(denom_item)
    numerator = get_amount_millions(num_item)

    answer = calculate_percentage(numerator, denominator, decimals=1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()