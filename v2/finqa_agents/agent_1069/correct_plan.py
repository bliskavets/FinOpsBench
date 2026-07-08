import argparse
from typing import List

# Import the previously defined tools
from tools import (
    list_years_between,
    bulk_fetch_depreciation_expenses,
    compute_total_amount,
)


def main():
    parser = argparse.ArgumentParser(description="Compute change in accumulated depreciation (2013-2015).")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the relevant fiscal years for the question.
    # ------------------------------------------------------------------
    years: List[int] = list_years_between(2013, 2015)

    # ------------------------------------------------------------------
    # 2. Fetch the depreciation expense for each of those years.
    # ------------------------------------------------------------------
    expenses_by_year = bulk_fetch_depreciation_expenses(years)  # dict year -> amount
    expenses_only = [expenses_by_year[y] for y in years]        # preserve chronological order

    # ------------------------------------------------------------------
    # 3. The change in accumulated depreciation equals the sum of the
    #    yearly depreciation expenses over the interval.
    # ------------------------------------------------------------------
    accumulated_change = compute_total_amount(expenses_only)

    # ------------------------------------------------------------------
    # 4. Persist the answer for evaluation.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(accumulated_change))


if __name__ == "__main__":
    main()
