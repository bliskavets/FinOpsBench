#!/usr/bin/env python
"""
correct_plan_augmented.py
-------------------------
Computes the percentage of *Class B-3* common stock relative to the **total of
all Class B common-stock classes** for the fiscal year 2009, **using the
*augmented* tool-layer (tools_augmented.py)**.

The calculation path mirrors how an autonomous agent is expected to gather the
information:

1. Discover which stock classes fall under *class_type* "B" via
   ``tools_augmented.list_stock_classes_by_type``.
2. For each of those classes fetch the 2009 share-count using
   ``tools_augmented.get_share_count`` (aliased as ``shares_for``).
3. Aggregate totals, derive the ratio for *Class B-3* and round to one decimal
   place (standard half-up), finally append a percent sign.

The script accepts one command-line argument:
    --output  Path of the file into which the answer string is written.

Example usage:
    python correct_plan_augmented.py --output answer.txt
"""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

# Import the augmented tool layer.
import tools_augmented as t_aug

###############################################################################
# Core logic ##################################################################
###############################################################################

def compute_b3_percentage(year: int = 2009) -> str:
    """Return the percentage of *Class B-3* common stock vs. **all** Class B
    common stock for the supplied ``year``.
    """

    # ---------------------------------------------------------------------
    # 1. Discover all "B"-type stock classes.
    # ---------------------------------------------------------------------
    class_b_names = t_aug.list_stock_classes_by_type("B")
    if not class_b_names:
        raise RuntimeError("No Class B stock classes discovered – database/tools inconsistent.")

    # ---------------------------------------------------------------------
    # 2. Retrieve share counts for each class.
    # ---------------------------------------------------------------------
    shares = {
        name: Decimal(str(t_aug.shares_for(name, year))) for name in class_b_names
    }

    # Validate presence of Class B-3.
    b3_name = "class b-3 common stock"
    if b3_name not in shares:
        raise RuntimeError(f"Missing expected stock class '{b3_name}' for year {year}.")

    # ---------------------------------------------------------------------
    # 3. Compute ratio and format.
    # ---------------------------------------------------------------------
    total_b_shares = sum(shares.values())
    if total_b_shares == 0:
        raise RuntimeError(f"Total Class B shares for year {year} is zero – cannot compute percentage.")

    b3_shares = shares[b3_name]
    percentage = (b3_shares / total_b_shares) * Decimal(100)

    rounded = percentage.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{rounded}%"

###############################################################################
# CLI wrapper #################################################################
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Compute Class B-3 share percentage for 2009 using augmented tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer = compute_b3_percentage(2009)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
