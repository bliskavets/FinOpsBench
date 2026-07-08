import argparse
from pathlib import Path

# Import the *augmented* tool-kit (built on top of the richer DB schema)
from tools_augmented import (
    list_all_expense_categories,
    get_yearly_total_for_expense_category,
    get_yearly_total_tax_benefit_for_category,
    calculate_effective_tax_rate,
)


TARGET_YEAR = 2016
TARGET_KEYWORD = "share-based compensation"  # case-insensitive match


def pick_share_based_category() -> str:
    """Return the exact category name that refers to share-based compensation.

    The augmented DB may contain many expense categories (some distractions).
    We therefore query the full list first and then pick the one that contains
    our target keyword. This keeps the solution independent of the *exact*
    spelling used when the DB was generated.
    """
    for name in list_all_expense_categories():
        if TARGET_KEYWORD.lower() in name.lower():
            return name
    raise RuntimeError("Could not locate the share-based compensation category in DB.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2016 effective tax rate on share-based compensation using the augmented tool-kit.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: identify the correct expense category programmatically
    # ------------------------------------------------------------------
    sbc_category = pick_share_based_category()

    # ------------------------------------------------------------------
    # Step 2: fetch the yearly totals (expense & related tax benefit)
    # ------------------------------------------------------------------
    expense = get_yearly_total_for_expense_category(TARGET_YEAR, sbc_category)
    tax_benefit = get_yearly_total_tax_benefit_for_category(TARGET_YEAR, sbc_category)

    # ------------------------------------------------------------------
    # Step 3: transform the raw figures into the requested metric
    # ------------------------------------------------------------------
    effective_rate = calculate_effective_tax_rate(expense, tax_benefit)

    # ------------------------------------------------------------------
    # Step 4: format exactly as expected (one decimal + "%")
    # ------------------------------------------------------------------
    answer = f"{effective_rate}%"

    # Persist the answer for the evaluation harness
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()