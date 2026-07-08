#!/usr/bin/env python3
"""
correct_plan.py

Deterministic program that uses ONLY the abstractions exposed in ``tools.py`` to
solve the task:

    In 2013, what was the balance in the investment-securities portfolio WITHOUT
    HTM securities, expressed in U.S. dollars **billions**.

The plan (explicitly reflected in code):
1. Use the helper tool ``fetch_investment_portfolio_amount`` to obtain the
   2013 *period-end* amount for the investment-securities portfolio (returned in
   **millions** of USD).
2. Convert that figure from millions to billions via the tool
   ``convert_millions_to_billions``.
3. Retrieve the 2013 HTM balance (already in billions) with the tool
   ``fetch_htm_balance``.
4. Subtract HTM balance from the period-end amount to obtain the portfolio value
   *excluding* HTM securities.
5. Format the number with one decimal place, as in the reference answer, and
   write it to the path provided via ``--output``.

No hidden constants are hard-coded – all numeric information is fetched through
proper tool calls.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools import (
    convert_millions_to_billions,
    fetch_htm_balance,
    fetch_investment_portfolio_amount,
)

# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def compute_2013_portfolio_without_htm() -> str:
    """Return the desired figure as a *string* (one decimal place)."""
    # Step 1: obtain period-end investment-securities portfolio (millions USD)
    period_end_mn = fetch_investment_portfolio_amount(year=2013, measurement="period_end")

    # Step 2: convert to billions
    period_end_bn = convert_millions_to_billions(period_end_mn)

    # Step 3: fetch HTM balance (billions USD)
    htm_bn = fetch_htm_balance(2013)

    # Step 4: subtract to exclude HTM portion
    without_htm_bn = period_end_bn - htm_bn

    # Step 5: round / format
    return f"{without_htm_bn:.1f}"

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the required financial figure.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_2013_portfolio_without_htm()

    # Persist the answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
