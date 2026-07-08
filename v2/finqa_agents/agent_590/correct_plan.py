import argparse
from typing import Optional

# Import the high-level tools that wrap database access and math helpers
from tools import (
    list_expense_categories,
    get_expense_amount,
    calculate_percentage_growth,
    format_percentage,
)

TARGET_CATEGORY_KEYWORDS = [
    "general and administrative expense",  # exact wording from scenario
    "general & administrative",            # be a bit defensive
]

def find_ga_category() -> Optional[str]:
    """Return the exact category string in the DB that corresponds to G&A expense."""
    categories = list_expense_categories()
    # First try exact match (case-insensitive)
    for cat in categories:
        if cat.lower() == TARGET_CATEGORY_KEYWORDS[0]:
            return cat
    # Fallback: look for any category that contains the keywords
    for cat in categories:
        if "general" in cat.lower() and "administrative" in cat.lower():
            return cat
    return None


def main(output_path: str):
    # ------------------------------------------------------------------
    # 1. Identify the correct expense category in the database
    # ------------------------------------------------------------------
    ga_category = find_ga_category()
    if ga_category is None:
        raise RuntimeError("Could not locate General & Administrative expense category in DB.")

    # ------------------------------------------------------------------
    # 2. Retrieve the expense magnitudes for the two years of interest
    # ------------------------------------------------------------------
    amount_2015 = get_expense_amount(ga_category, 2015)
    amount_2016 = get_expense_amount(ga_category, 2016)

    # ------------------------------------------------------------------
    # 3. Calculate the percentage growth from 2015 to 2016
    # ------------------------------------------------------------------
    pct_growth = calculate_percentage_growth(amount_2015, amount_2016)

    # ------------------------------------------------------------------
    # 4. Format the answer exactly as expected (one decimal place + '%')
    # ------------------------------------------------------------------
    answer_str = format_percentage(pct_growth, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist the answer to the requested output file
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage growth in G&A expense (2015→2016)")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()
    main(args.output)
