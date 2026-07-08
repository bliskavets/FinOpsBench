import argparse
from typing import Optional

# Import augmented toolset
from tools_augmented import (
    list_expense_categories,
    get_expense_amount_cents,
    cents_to_millions,
    calculate_percentage_growth,
    format_percentage,
)

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------
TARGET_KEYWORDS = [
    "general and administrative expense",
    "general & administrative",  # alternate ampersand spelling
]

def locate_ga_category() -> Optional[str]:
    """Return the exact DB category that corresponds to G&A expense."""
    categories = list_expense_categories()
    # 1) try exact canonical match first
    for cat in categories:
        if cat.lower() == TARGET_KEYWORDS[0]:
            return cat
    # 2) fallback: fuzzy containment of keywords
    for cat in categories:
        cat_l = cat.lower()
        if "general" in cat_l and "administrative" in cat_l:
            return cat
    return None

# --------------------------------------------------------------------------------------
# Main routine that executes the correct multi-hop plan using augmented tools
# --------------------------------------------------------------------------------------

def main(output_path: str):
    # Step 1: Discover the correct expense category name in the DB
    ga_category = locate_ga_category()
    if ga_category is None:
        raise RuntimeError("Unable to find the 'General & Administrative' category in DB.")

    # Step 2: Retrieve raw amounts for 2015 and 2016 (in cents, negative numbers)
    amt_2015_cents = get_expense_amount_cents(ga_category, 2015)
    amt_2016_cents = get_expense_amount_cents(ga_category, 2016)

    # Step 3: Convert the raw cents values to *millions of dollars* (absolute magnitudes)
    amt_2015_millions = cents_to_millions(amt_2015_cents, absolute=True)
    amt_2016_millions = cents_to_millions(amt_2016_cents, absolute=True)

    # Step 4: Compute percentage growth from 2015 → 2016
    pct_growth = calculate_percentage_growth(amt_2015_millions, amt_2016_millions)

    # Step 5: Format as a percentage string with one decimal place
    answer = format_percentage(pct_growth, decimals=1)

    # Step 6: Persist answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage growth in G&A expense (augmented DB scenario)")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()
    main(args.output)
