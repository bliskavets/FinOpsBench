import argparse
from datetime import date
from typing import List

from tools_augmented import (
    list_report_dates,
    list_foreign_subsidiaries,
    get_cash_balance_bln,
    sum_numbers,
    difference,
    round_to_single_decimal,
)


def _parse_iso(d: str) -> date:
    """Convert yyyy-mm-dd string to datetime.date object."""
    return date.fromisoformat(d)


def _select_fiscal_year_end(target_year: int, dates: List[str]) -> str:
    """Pick the latest September (month==9) date for the given year."""
    sept_dates = [d for d in dates if _parse_iso(d).year == target_year and _parse_iso(d).month == 9]
    if not sept_dates:
        raise ValueError(f"No September report date recorded for fiscal year {target_year}.")
    return max(sept_dates)  # ISO strings compare lexicographically same as dates


def main():
    parser = argparse.ArgumentParser(description="Compute increase in foreign cash holdings (augmented plan)")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1️⃣  Identify the relevant fiscal-year-end dates
    all_dates = list_report_dates()
    date_2008 = _select_fiscal_year_end(2008, all_dates)
    date_2007 = _select_fiscal_year_end(2007, all_dates)

    # 2️⃣  Fetch foreign subsidiaries
    foreign_subs = list_foreign_subsidiaries()

    # 3️⃣  Aggregate cash balances **only for subsidiaries that actually have data on both dates**
    balances_2008 = []
    balances_2007 = []
    for sub in foreign_subs:
        try:
            bal_08 = get_cash_balance_bln(sub, date_2008)
            bal_07 = get_cash_balance_bln(sub, date_2007)
        except ValueError:
            # Subsidiary lacks a balance for at least one of the dates → ignore it for comparability
            continue
        balances_2008.append(bal_08)
        balances_2007.append(bal_07)

    total_2008 = sum_numbers(balances_2008)
    total_2007 = sum_numbers(balances_2007)

    # 4️⃣  Compute and round the increase
    increase_raw = difference(total_2008, total_2007)
    answer = round_to_single_decimal(increase_raw)

    # 5️⃣  Persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
