import argparse
from datetime import date
from tools import (
    get_available_foreign_cash_report_dates,
    get_foreign_cash_amount,
    compute_difference,
)

def find_relevant_dates() -> tuple[str, str]:
    """Return the ISO date strings for FY-2008 and FY-2007 year-end reports.

    The database may contain more dates than those two; we need to pick
    the pair that correspond to September year-end closes of 2008 and 2007.
    """
    dates = get_available_foreign_cash_report_dates()
    # Convert to date objects for easier filtering / comparison
    parsed = [date.fromisoformat(d) for d in dates]

    # We assume fiscal year ends in September (as in scenario). Find the two
    # most recent September dates <= 2008-09-30.
    sept_dates = [d for d in parsed if d.month == 9]
    sept_dates.sort()  # ascending

    # Expect at least the two required dates
    target_2008 = max([d for d in sept_dates if d.year == 2008])
    target_2007 = max([d for d in sept_dates if d.year == 2007])
    return target_2008.isoformat(), target_2007.isoformat()


def main():
    parser = argparse.ArgumentParser(
        description="Compute increase in foreign subsidiary cash holdings (correct plan)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    date_2008, date_2007 = find_relevant_dates()

    amt_2008 = get_foreign_cash_amount(date_2008)
    amt_2007 = get_foreign_cash_amount(date_2007)

    increase = compute_difference(amt_2008, amt_2007)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()