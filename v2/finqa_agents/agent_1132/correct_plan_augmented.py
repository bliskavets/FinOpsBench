#!/usr/bin/env python3
"""
correct_plan_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~
Deterministic program that solves the task **using ONLY the abstractions**
exposed in ``tools_augmented.py`` (the richer tool-set for the augmented DB).

Task recap
-----------
In 2013, what was the balance in the investment-securities portfolio *without*
held-to-maturity (HTM) securities, expressed in U.S. dollars **billions**?

High-level algorithm (mirrors the reasoning an agent should perform)
-------------------------------------------------------------------
1. Obtain the internal *snapshot_id* for the 2013 **period-end** portfolio via
   ``fetch_snapshot_id``.
2. Enumerate all asset classes that belong to that snapshot with
   ``list_asset_classes``.
3. For each asset class, fetch its amount (in **millions** USD) using
   ``fetch_component_amount`` and convert the figure to **billions** through
   ``convert_unit``.
4. Aggregate the amounts **excluding** the "HTM" component.
5. Round / format the resulting number with one decimal place.

No numeric constants from the original report are hard-coded – everything is
pulled from the database via the public tools.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    convert_unit,
    fetch_component_amount,
    fetch_snapshot_id,
    list_asset_classes,
)

# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_portfolio_without_htm_2013() -> str:
    """Return the desired figure as a string with **one** decimal place."""
    # Step 1: identify the relevant snapshot (2013 period-end)
    snapshot_id = fetch_snapshot_id(2013, "period_end")

    # Step 2 & 3: iterate over components, convert units, accumulate
    total_without_htm_bn = 0.0
    for asset_class in list_asset_classes(snapshot_id):
        amount_mn = fetch_component_amount(snapshot_id, asset_class)
        amount_bn = convert_unit(amount_mn, from_unit="millions", to_unit="billions")
        if asset_class.upper() != "HTM":  # exclude HTM
            total_without_htm_bn += amount_bn

    # Step 4: formatting (round-half-even not critical; default is fine)
    return f"{total_without_htm_bn:.1f}"


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute 2013 portfolio balance excluding HTM (augmented plan).")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_portfolio_without_htm_2013()

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
