#!/usr/bin/env python3
"""
correct_plan.py

Uses the high-level tools defined in ``tools.py`` to compute the answer to the
question:

    "What was the net notional amounts of purchases and sales under SFAS 140 in
    2003 (US$ billions)?"

The net amount equals purchases – sales.  The script fetches the individual
notional amounts via the abstraction layer (no direct SQL) and writes the final
numeric answer as a plain string to the file specified by ``--output``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

# Import tool functions (the only allowed data-access interface).
from tools import get_purchase_notional_for_year, get_sale_notional_for_year


YEAR_OF_INTEREST = 2003  # problem statement focuses on 2003


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Destination file in which to store the answer"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: obtain individual notional amounts through the provided tools
    # ------------------------------------------------------------------
    purchases_bil = get_purchase_notional_for_year(YEAR_OF_INTEREST)
    sales_bil = get_sale_notional_for_year(YEAR_OF_INTEREST)

    # ------------------------------------------------------------------
    # Step 2: compute the net amount (purchases minus sales)
    # ------------------------------------------------------------------
    net_bil = purchases_bil - sales_bil

    # ------------------------------------------------------------------
    # Step 3: write the result – must be plain text so the evaluator can compare
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(int(net_bil)))


if __name__ == "__main__":
    main()
