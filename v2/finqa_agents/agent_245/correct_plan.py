import argparse
from datetime import datetime

from tools import (
    list_purchase_period_ids_for_year,
    get_period_start_date,
    get_public_program_shares_for_period,
)


# -------------------------------------------------------------
# Helper
# -------------------------------------------------------------
CUTOFF_STR = "2006-11-26"
CUTOFF_DATE = datetime.strptime(CUTOFF_STR, "%Y-%m-%d")


def compute_percentage_for_2006() -> str:
    """Follow the multi-step reasoning path (using the tools)
    to obtain the requested percentage for 2006.

    Steps
    -----
    1. Retrieve all purchase-period IDs for 2006.
    2. For every ID obtain (a) the period start‐date and (b) the number of
       shares purchased under publicly announced programs.
    3. Compute the total shares (denominator).
    4. Compute the shares whose period start-date is on/after the cutoff
       2006-11-26 (numerator).
    5. Return percentage rounded to one decimal place, suffixed by "%".
    """
    period_ids = list_purchase_period_ids_for_year(2006)

    total_shares = 0
    shares_on_or_after_cutoff = 0

    for pid in period_ids:
        start_date_iso = get_period_start_date(pid)  # e.g. "2006-10-01"
        shares = get_public_program_shares_for_period(pid)

        # Update denominator
        total_shares += shares

        # Convert to datetime for comparison
        start_dt = datetime.strptime(start_date_iso, "%Y-%m-%d")
        if start_dt >= CUTOFF_DATE:
            shares_on_or_after_cutoff += shares

    if total_shares == 0:
        percent = 0.0
    else:
        percent = (shares_on_or_after_cutoff / total_shares) * 100

    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage_for_2006()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
