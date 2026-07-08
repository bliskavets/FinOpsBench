import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    get_opening_balance,
    list_movement_categories,
    get_movement_amount,
)

def compute_year_end_balance(year: int) -> float:
    """Re-construct the year-end balance by starting from the opening balance
    and adding all individual movement amounts for the same year.  This mimics
    how the financial roll-forward is presented in the source disclosure.
    """
    opening = get_opening_balance(year)

    # Discover which movement categories exist for the year (first hop)
    categories: List[str] = list_movement_categories(year)

    # Aggregate movements across all categories (second hop per category)
    total_movements = 0.0
    for cat in categories:
        amt = get_movement_amount(year, cat)
        total_movements += amt

    return opening + total_movements

def percentage_change(start: float, end: float) -> float:
    if start == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (end - start) / start * 100.0

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2015 percentage change in uncertain tax positions using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    year = 2015

    # Hop 1: obtain opening balance
    opening_balance = get_opening_balance(year)

    # Hop 2+: reconstruct ending balance through movements
    ending_balance = compute_year_end_balance(year)

    # Final calculation
    pct = percentage_change(opening_balance, ending_balance)
    answer = f"{pct:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()