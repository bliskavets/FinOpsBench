#!/usr/bin/env python3
"""
correct_plan.py

Derives the answer to the question
    "What is the total value of non-vested shares as of May 31, 2009 (in millions)?"
by orchestrating the tools defined in tools.py.

The reasoning chain implemented here is identical to what a competent agent
would have to discover:
1. Fetch the share-award amount (in thousands) for the "non-vested" row on
   2009-05-31.
2. Fetch the weighted-average grant-date fair value per share for the same
   row/date.
3. Convert the share-award figure from thousands to absolute number of shares.
4. Multiply by the fair value to get the total dollar amount.
5. Convert dollars to millions (rounded as specified by the tool).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools import (
    get_share_awards_thousands,
    get_weighted_fair_value,
    convert_thousands_to_shares,
    dollars_to_millions,
)

def main(argv: list[str] | None = None) -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description=(
            "Compute total value of non-vested shares as of 2009-05-31 (in millions)."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args(argv)

    # ---------------------------------------------------------------------
    # Step 1 & 2 – Retrieve raw data from the database via tools.
    # ---------------------------------------------------------------------
    entry_label = "non-vested"
    ref_date = "2009-05-31"  # ISO format matches DB

    share_awards_thousands = get_share_awards_thousands(entry_label, ref_date)
    fair_value_per_share = get_weighted_fair_value(entry_label, ref_date)

    # ---------------------------------------------------------------------
    # Step 3 – Unit conversion: thousands ➜ absolute shares.
    # ---------------------------------------------------------------------
    total_shares = convert_thousands_to_shares(share_awards_thousands)

    # ---------------------------------------------------------------------
    # Step 4 – Dollar amount.
    # ---------------------------------------------------------------------
    total_value_dollars = total_shares * fair_value_per_share

    # ---------------------------------------------------------------------
    # Step 5 – Convert to millions for final reporting.
    # ---------------------------------------------------------------------
    total_value_millions = dollars_to_millions(total_value_dollars)

    # ---------------------------------------------------------------------
    # Persist the answer as a simple string (e.g., "32.0").
    # ---------------------------------------------------------------------
    Path(args.output).write_text(f"{total_value_millions}")


if __name__ == "__main__":
    main()
