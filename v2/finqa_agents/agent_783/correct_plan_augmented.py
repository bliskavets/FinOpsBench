import argparse
from tools_augmented import (
    list_liquid_categories,
    sum_investment_categories,
    get_tangible_book_value,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# This script follows a multi-step logic path that mirrors the one we expect a
# competent agent to discover when the only things it can do are call tools.
#
# Steps
#   1. Ask the DB which investment "categories" are liquid.
#   2. Sum the amounts for those categories on 2009-12-31.
#   3. Retrieve tangible book value for the same date.
#   4. Compute rounded integer percentage (part / whole).
#   5. Persist the answer so the evaluation harness can compare it with the
#      agent’s output.
# ---------------------------------------------------------------------------

TARGET_DATE = "2009-12-31"  # ISO date string


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of tangible book value comprised of cash & equivalents + mutual fund investments for 2009-12-31 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ----- Step 1: Determine which categories are liquid. -----
    liquid_categories = list_liquid_categories()  # e.g., ['cash_equivalents', 'mutual_fund_investments']

    # ----- Step 2: Sum those categories for the reporting date. -----
    liquid_total = sum_investment_categories(TARGET_DATE, liquid_categories)  # expected 1.4 (billions USD)

    # ----- Step 3: Get tangible book value for the same date. -----
    tangible_book_value = get_tangible_book_value(TARGET_DATE)  # expected 2.2 (billions USD)

    # ----- Step 4: Compute the percentage. -----
    percentage = calculate_percentage(liquid_total, tangible_book_value)  # expected 64

    answer = f"{percentage}%"  # '64%'

    # ----- Step 5: Persist result. -----
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()