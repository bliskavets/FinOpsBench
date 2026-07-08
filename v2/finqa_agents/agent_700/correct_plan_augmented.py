import argparse
import os

from tools_augmented import (
    lookup_category_code,
    fetch_quarterly_interest_expense,
    sum_amounts_thousand,
    convert_thousand_to_million,
    compute_percent_increase,
)


def aggregate_yearly_interest_million(year: int, category_description: str) -> float:
    """Helper: aggregate four quarterly figures into a single *million* USD value."""
    # 1️⃣ map description → internal category code
    cat_code = lookup_category_code(category_description)

    # 2️⃣ pull the four quarterly numbers (*thousands* USD)
    quarterly_thousand = fetch_quarterly_interest_expense(year, cat_code)

    # 3️⃣ aggregate & convert units
    total_thousand = sum_amounts_thousand(quarterly_thousand)
    total_million = convert_thousand_to_million(total_thousand)
    return total_million


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent increase of interest expense allocable to continuing operations (augmented path)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Retrieve and aggregate yearly interest expense (in millions USD)
    # ------------------------------------------------------------------
    expense_2011_mn = aggregate_yearly_interest_million(2011, "continuing_operations")
    expense_2012_mn = aggregate_yearly_interest_million(2012, "continuing_operations")

    # ------------------------------------------------------------------
    # Compute percentage increase from 2011 → 2012
    # ------------------------------------------------------------------
    percent_inc = compute_percent_increase(expense_2011_mn, expense_2012_mn)

    answer = f"{percent_inc:.1f}%"  # expected: 11.2%

    # ensure output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
