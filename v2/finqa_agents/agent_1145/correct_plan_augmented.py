import argparse
from typing import List

from tools_augmented import (
    list_categories_for_classification,
    get_amount,
    compute_percentage,
)

"""
correct_plan_augmented.py
=========================
Derives the answer to the question *using the AUGMENTED tool-set*.
The goal is to exercise several hops:

1. Discover which obligation categories for 2006 are classified as
   long-term → list_categories_for_classification(year, 'long_term').
2. Fetch the individual amounts for every long-term category and sum them to
   re-create the total outstanding balance for 2006.
3. Identify the category / categories that represent the current portion –
   list_categories_for_classification(year, 'current_component') – and fetch
   their amounts via get_amount.
4. Compute the percentage of current ÷ total using compute_percentage().
5. Round to a whole percent and write the answer.

The final answer is written to the file specified by --output.
"""


def sum_amounts(year: int, categories: List[str]) -> int:
    """Utility helper to aggregate get_amount() over a list of categories."""
    total = 0
    for cat in categories:
        amt = get_amount(year, cat)
        if amt is None:
            raise RuntimeError(f"Missing amount for year={year}, category='{cat}'")
        total += amt
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    YEAR = 2006

    # ------------------------------------------------------------------
    # Step 1: discover categories classified as long-term & current
    # ------------------------------------------------------------------
    long_term_cats = list_categories_for_classification(YEAR, "long_term")
    current_cats   = list_categories_for_classification(YEAR, "current_component")

    if not long_term_cats:
        raise RuntimeError("No long-term categories found for 2006 – DB corrupt?")
    if not current_cats:
        raise RuntimeError("No current-component categories found for 2006.")

    # ------------------------------------------------------------------
    # Step 2: aggregate amounts
    # ------------------------------------------------------------------
    total_outstanding = sum_amounts(YEAR, long_term_cats)
    current_component = sum_amounts(YEAR, current_cats)

    # ------------------------------------------------------------------
    # Step 3: compute percentage (rounded to two decimals first)
    # ------------------------------------------------------------------
    pct_exact = compute_percentage(current_component, total_outstanding, precision=2)

    # Disclosure phrases the answer as a whole percent (no decimals)
    answer = f"{round(pct_exact):d}%"

    # ------------------------------------------------------------------
    # Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
