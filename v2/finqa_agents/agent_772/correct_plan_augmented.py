#!/usr/bin/env python3
"""
correct_plan_augmented.py

Ground-truth solution that navigates the AUGMENTED tool layer to answer the
question:

    "What percentage of total AFUDC in 2016 accounted for allowance for
     borrowed funds used during construction?"

The script mimics the multi-step reasoning an autonomous agent must perform
when only the abstractions exposed in *tools_augmented.py* are available.  No
raw SQL is issued; every piece of data is fetched through the sanctioned tool
APIs.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

# --- Import ONLY the public tools from the augmented toolbox ----------------
from tools_augmented import (
    list_afudc_metric_names,
    get_metric_id,
    get_afudc_amount,
)


# ---------------------------------------------------------------------------
# Helper functions that emulate the reasoning chain
# ---------------------------------------------------------------------------

BORROWED_KEYWORD = "borrowed"
OTHER_KEYWORD = "other"


def _identify_metric_names(metric_names: List[str]):
    """Return the canonical AFUDC metric names for *borrowed* and *other* funds.

    The augmented DB contains several AFUDC metric names (some are red herrings).
    We rely on simple substring matching to pick the correct ones.
    """
    borrowed_name = None
    other_name = None

    for name in metric_names:
        lname = name.lower()
        if BORROWED_KEYWORD in lname and borrowed_name is None:
            borrowed_name = name
        elif OTHER_KEYWORD in lname and other_name is None:
            # Make sure we are not confusing "other" appearing inside a longer
            # irrelevant string.  The canonical name contains the exact word.
            other_name = name

    if borrowed_name is None or other_name is None:
        raise RuntimeError("Failed to locate the required AFUDC metric names in the toolbox.")

    return borrowed_name, other_name


def compute_percentage(year: int = 2016) -> str:
    """Derive the requested percentage for the specified *year*."""
    # 1. Discover which AFUDC metrics are even available.
    metric_names = list_afudc_metric_names()

    # 2. Isolate the precise metric names for borrowed vs. other funds.
    borrowed_name, other_name = _identify_metric_names(metric_names)

    # 3. Translate those names into internal IDs (another indirection hop).
    borrowed_id = get_metric_id(borrowed_name)
    other_id = get_metric_id(other_name)

    # 4. Retrieve the numeric dollar amounts for the year of interest.
    borrowed_amt = get_afudc_amount(year, borrowed_id)
    other_amt = get_afudc_amount(year, other_id)

    # 5. Arithmetic to compute the share (rounded to 1 decimal place).
    total = borrowed_amt + other_amt
    if total == 0:
        raise ZeroDivisionError(f"Total AFUDC for year {year} is zero; cannot compute percentage.")

    pct = round(borrowed_amt / total * 100, 1)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the ground-truth answer via augmented tool chain.")
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    answer = compute_percentage(2016)

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
