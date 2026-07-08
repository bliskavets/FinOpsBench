#!/usr/bin/env python
"""
correct_plan.py
---------------
Determines the percentage of *Class B-3* common stock relative to the total of
all Class B common-stock classes for the year 2009.

The script **must** use only the abstractions exposed in *tools.py* – it may
*not* query the database directly.  The high-level reasoning is:

1. Discover the available Class B stock-class labels via
   ``tools.list_class_b_stock_classes``.
2. For each label, fetch the 2009 share-count using ``tools.get_share_count``.
3. Aggregate the totals and compute the ratio for *Class B-3*.
4. Round to one decimal place (standard “half-up”), append a percent sign and
   write the string to the path supplied via ``--output``.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import tools  # the synthetic-environment helper library created earlier


def compute_class_b3_percentage(year: int = 2009) -> str:
    """Return the percentage of Class B-3 shares vs. *all* Class B shares for
    the specified ``year``.

    The calculation is performed with ``decimal.Decimal`` for exact rounding
    behaviour and then formatted with a trailing “%”.
    """

    # ---------------------------------------------------------------------
    # 1. Gather inputs via the exposed tools.
    # ---------------------------------------------------------------------
    class_b_labels = tools.list_class_b_stock_classes()

    # Map stock-class → share-count (Decimal for precision)
    shares = {
        label: Decimal(str(tools.get_share_count(label, year)))
        for label in class_b_labels
    }

    # ---------------------------------------------------------------------
    # 2. Core arithmetic.
    # ---------------------------------------------------------------------
    total_shares = sum(shares.values())
    b3_shares = shares.get("class b-3 common stock")
    if b3_shares is None:
        raise RuntimeError("Database/tooling does not contain Class B-3 entry for the requested year.")

    percentage = (b3_shares / total_shares) * Decimal(100)

    # Round to one decimal place using conventional (half-up) rounding.
    rounded = percentage.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    return f"{rounded}%"


def main() -> None:  # pragma: no cover – CLI wrapper is trivial to test manually
    parser = argparse.ArgumentParser(description="Compute the Class B-3 share-percentage for 2009.")
    parser.add_argument("--output", required=True, help="File path to write the answer string.")
    args = parser.parse_args()

    answer = compute_class_b3_percentage(year=2009)

    # Ensure the output directory exists (quality of life).
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
