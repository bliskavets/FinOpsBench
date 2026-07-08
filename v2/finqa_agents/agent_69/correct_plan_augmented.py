import argparse
from typing import List

from tools_augmented import (
    get_amortisable_intangible_categories,
    get_accumulated_amortisation_thousand,
    convert_thousand_to_million,
    get_annual_amortisation_expense,
    sum_numbers,
)


def compute_accumulated_amortisation_end_2007() -> float:
    """Compute the accumulated amortisation balance at 31-Dec-2007 (in millions USD).

    Strategy (multi-hop):
      1. Identify which intangible-asset categories are amortisable.
      2. For each such category, obtain the accumulated amortisation balance
         that already exists at 31-Dec-2005 (stored in *thousands* USD).
      3. Convert those 2005 balances to *millions* and aggregate them.
      4. For every amortisable category, fetch the amortisation expenses that
         will be recorded in 2006 *and* 2007 (already expressed in millions).
      5. Sum all category-level expenses for the two years.
      6. Add the opening (2005) accumulated balance to the 2006-2007 expenses
         to obtain the closing accumulated amortisation at 31-Dec-2007.
    """

    # ------------------------------------------------------------------
    # 1. Categories subject to amortisation
    # ------------------------------------------------------------------
    amortisable_categories: List[str] = get_amortisable_intangible_categories()

    # ------------------------------------------------------------------
    # 2. Opening accumulated balance at 31-Dec-2005 (per category → aggregate)
    # ------------------------------------------------------------------
    opening_balances_thousand: List[float] = []
    for cat in amortisable_categories:
        opening_balances_thousand.append(
            get_accumulated_amortisation_thousand(cat, 2005)
        )

    opening_total_million = convert_thousand_to_million(
        sum_numbers(opening_balances_thousand)
    )

    # ------------------------------------------------------------------
    # 3. Amortisation expenses for 2006 and 2007 (per category → aggregate)
    # ------------------------------------------------------------------
    amortisation_expenses_million: List[float] = []
    for yr in (2006, 2007):
        for cat in amortisable_categories:
            amortisation_expenses_million.append(
                get_annual_amortisation_expense(cat, yr)
            )

    amortisation_total_million = sum_numbers(amortisation_expenses_million)

    # ------------------------------------------------------------------
    # 4. Closing accumulated amortisation at 31-Dec-2007
    # ------------------------------------------------------------------
    closing_balance_2007_million = opening_total_million + amortisation_total_million

    # One decimal place, matching the expected answer format.
    return round(closing_balance_2007_million, 1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate accumulated amortisation at year-end 2007 (in millions)."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer_value = compute_accumulated_amortisation_end_2007()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()