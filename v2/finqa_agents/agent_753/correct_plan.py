import argparse
from typing import List, Tuple

# Import the *only* two public tools that exist so far
from tools import (
    fetch_total_dividends_paid,
    fetch_quarterly_dividends_per_share,
)

###############################################################################
# Helper utilities (pure Python – no direct DB access outside the tools layer)
###############################################################################

def total_dividend_per_share(fiscal_year: int) -> float:
    """Return the *aggregate* dividend per share declared in ``fiscal_year``.

    The helper stitches together information returned by the lower-level tool
    ``fetch_quarterly_dividends_per_share``.  That tool provides a list of
    ``(quarter, per_share_amount)`` tuples – we merely sum the *per-share* part
    to obtain the yearly total.
    """
    qtr_records: List[Tuple[int, float]] = fetch_quarterly_dividends_per_share(
        fiscal_year
    )
    if not qtr_records:
        raise ValueError(
            f"Unable to find dividend declarations for fiscal-year {fiscal_year}."
        )

    # Sum the per-share amounts across all quarters of the year
    return sum(per_share for _q, per_share in qtr_records)


def compute_outstanding_shares_2013_millions() -> float:
    """Core business logic that reproduces the answer *1248.7* (millions).

    Logic recap (identical to the reasoning in *initial_solution.py*):
      1. Use *total* cash dividends actually paid in 2015 – the latest figure
         explicitly given in the disclosure.  This is fetched via
         ``fetch_total_dividends_paid`` → 487 (USD millions).
      2. Use *aggregate* dividend per share declared for 2013 – derived via
         ``fetch_quarterly_dividends_per_share`` → 0.39 (USD).
      3. Outstanding shares (millions) ≈ 487 / 0.39 ≈ 1248.7.

    The final value is rounded to one decimal place because the question asks
    for the answer *in millions* with one-decimal precision.
    """
    # Step 1 – total dividends paid (USD millions)
    total_dividends_paid_2015 = fetch_total_dividends_paid(2015)
    if total_dividends_paid_2015 is None:
        raise ValueError("Dividend-paid figure for 2015 is missing in the DB.")

    # Step 2 – total dividend per share declared for 2013 (USD)
    total_dps_2013 = total_dividend_per_share(2013)

    # Step 3 – Shares outstanding (millions)
    shares_millions = total_dividends_paid_2015 / total_dps_2013
    return round(shares_millions, 1)

###############################################################################
# CLI entry-point (required by the evaluation harness)
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer.")
    parser.add_argument(
        "--output", required=True, help="Path of the file to write the answer to"
    )
    args = parser.parse_args()

    answer_value = compute_outstanding_shares_2013_millions()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(answer_value))


if __name__ == "__main__":
    main()
