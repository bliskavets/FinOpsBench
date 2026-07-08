import argparse
from pathlib import Path

# Import tools from tools.py (they live in the same package directory)
from tools import (
    list_available_report_dates,
    get_non_trade_receivable_amount,
    calculate_difference,
)

# The two statement dates we care about, expressed in the same ISO format
NEWER_DATE = "2005-09-24"  # September 24, 2005
OLDER_DATE = "2004-09-25"  # September 25, 2004


def main():
    parser = argparse.ArgumentParser(description="Compute the change in non-trade receivables between two fiscal dates.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # 1. Discover what dates are available (demonstrates usage of an exploration tool).
    available_dates = list_available_report_dates()
    if NEWER_DATE not in available_dates or OLDER_DATE not in available_dates:
        raise ValueError("Required report dates are missing from the database.")

    # 2. Retrieve the amounts for each of the two target dates.
    amount_newer = get_non_trade_receivable_amount(NEWER_DATE)
    amount_older = get_non_trade_receivable_amount(OLDER_DATE)

    # 3. Compute the absolute change (newer – older) in millions.
    change_millions = calculate_difference(amount_newer, amount_older)

    # 4. Persist the answer.
    output_path = Path(args.output)
    output_path.write_text(str(change_millions))


if __name__ == "__main__":
    main()