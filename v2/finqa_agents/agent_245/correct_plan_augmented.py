import argparse
from datetime import datetime

from tools_augmented import (
    list_period_ids_for_fiscal_year,
    get_period_start_date,
    sum_public_shares_in_period,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
FISCAL_YEAR = 2006
CUTOFF_ISO = "2006-11-26"  # inclusive
CUTOFF_DT = datetime.strptime(CUTOFF_ISO, "%Y-%m-%d")


# ---------------------------------------------------------------------------
# Core logic (pure python + imported *tools*)
# ---------------------------------------------------------------------------

def compute_answer() -> str:
    """Return the percentage string answering the question.

    Steps
    -----
    1. Obtain all calendar‐period IDs for the fiscal year 2006.
    2. For each period, fetch (a) its start date and (b) the *public* shares
       purchased in that period.
    3. Accumulate the denominator (all 2006 public shares) and the numerator
       (public shares whose period starts on/after 2006-11-26).
    4. Compute percentage and format to one decimal place plus "%".
    """
    period_ids = list_period_ids_for_fiscal_year(FISCAL_YEAR)

    total_public_shares = 0
    public_shares_after_cutoff = 0

    for pid in period_ids:
        start_date_iso = get_period_start_date(pid)  # YYYY-MM-DD
        start_dt = datetime.strptime(start_date_iso, "%Y-%m-%d")

        shares_in_period = sum_public_shares_in_period(pid)
        total_public_shares += shares_in_period

        if start_dt >= CUTOFF_DT:
            public_shares_after_cutoff += shares_in_period

    # Guard against division by zero (shouldn't happen with provided data)
    percentage = 0.0 if total_public_shares == 0 else (
        public_shares_after_cutoff / total_public_shares * 100
    )

    return f"{percentage:.1f}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
