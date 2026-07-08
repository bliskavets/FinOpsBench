import argparse
from typing import List

from tools_augmented import (
    list_expense_categories,
    get_years_with_expense_for_category,
    get_expense_for_category_year,
)

# ---------------------------------------------------------------------------
# Helper functions implementing a multi-step reasoning chain on top of tools
# ---------------------------------------------------------------------------

TARGET_CATEGORY = "Rent"
TARGET_YEARS = {2011, 2012, 2013}


def identify_rent_category() -> str:
    """Return the canonical category name representing rent expenses.

    The database stores category names exactly as inserted by the generator, but
    in real use-cases an agent might need to discover or confirm the spelling.
    We therefore fetch the list of categories and pick the one that matches
    (case-insensitively) the token *rent*.
    """
    for cat in list_expense_categories():
        if cat.lower() == TARGET_CATEGORY.lower():
            return cat
    raise ValueError("Rent category not found in the database.")


def select_years_of_interest(rent_cat: str) -> List[int]:
    """Return years for which rent data exists and that fall within 2011–2013."""
    available_years = set(get_years_with_expense_for_category(rent_cat))
    years = sorted(available_years.intersection(TARGET_YEARS))
    if len(years) != 3:  # Defensive check: we expect all three years to be present
        raise ValueError("Unexpected set of years returned for rent category.")
    return years


def compute_average_rent(rent_cat: str, years: List[int]) -> float:
    """Compute average rent expense for the supplied years (in millions)."""
    total = 0.0
    for y in years:
        total += get_expense_for_category_year(rent_cat, y)
    return total / len(years)


# ---------------------------------------------------------------------------
# Main entry-point (stand-alone script behaviour)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Correct plan using augmented toolset to answer the rent-expense question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    rent_category_name = identify_rent_category()
    relevant_years = select_years_of_interest(rent_category_name)
    average_rent = compute_average_rent(rent_category_name, relevant_years)

    # Round to one decimal place as per expected answer format
    answer_str = str(round(average_rent, 1))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
