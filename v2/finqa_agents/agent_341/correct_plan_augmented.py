"""correct_plan_augmented.py

Uses the *augmented* tool-layer (tools_augmented.py) to compute the ratio of
long-term debt to total contractual obligations for the TOTAL period.

This file purposefully demonstrates the multi-hop chain required when the
information is split across several tables:
    1. Discover category IDs via list_categories()
    2. Discover the period ID whose label == "TOTAL" via list_periods()
    3. Fetch the required monetary amounts with get_amount_for_category_period()
    4. Compute and round the ratio, then persist to the --output path

No direct SQL is executed here; all data access is through the sanctioned tool
APIs so that an LLM agent can mimic the same reasoning steps.
"""
from __future__ import annotations

import sys
from argparse import ArgumentParser, Namespace
from typing import Dict

from tools_augmented import (
    list_categories,
    list_periods,
    get_amount_for_category_period,
)

# --------------------------------------------------------------------------- #
# Helper utilities                                                             #
# --------------------------------------------------------------------------- #

def _build_category_lookup() -> Dict[str, int]:
    """Return a case-insensitive mapping from category name → primary-key ID."""
    mapping: Dict[str, int] = {}
    for row in list_categories():
        mapping[row["name"].lower()] = row["id"]
    return mapping


def _get_total_period_id() -> int:
    """Locate the period whose label is exactly "TOTAL" (case-insensitive)."""
    for row in list_periods():
        if row["label"].lower() == "total":
            return row["id"]
    raise KeyError("Period label 'TOTAL' not found in database.")


# --------------------------------------------------------------------------- #
# Core computation                                                             #
# --------------------------------------------------------------------------- #

TARGET_LONG_TERM_NAME = "long-term debt"
TARGET_TOTAL_OBLIG_NAME = "total contractual obligations"


def compute_ratio() -> float:
    cat_lookup = _build_category_lookup()

    if TARGET_LONG_TERM_NAME not in cat_lookup:
        raise KeyError(f"Category '{TARGET_LONG_TERM_NAME}' absent from DB.")
    if TARGET_TOTAL_OBLIG_NAME not in cat_lookup:
        raise KeyError(f"Category '{TARGET_TOTAL_OBLIG_NAME}' absent from DB.")

    long_term_id = cat_lookup[TARGET_LONG_TERM_NAME]
    total_oblig_id = cat_lookup[TARGET_TOTAL_OBLIG_NAME]
    total_period_id = _get_total_period_id()

    long_term_amt = get_amount_for_category_period(long_term_id, total_period_id)
    overall_amt = get_amount_for_category_period(total_oblig_id, total_period_id)

    if overall_amt == 0:
        raise ZeroDivisionError("Total contractual obligations is zero – cannot compute ratio.")

    return long_term_amt / overall_amt


# --------------------------------------------------------------------------- #
# CLI entry‐point                                                              #
# --------------------------------------------------------------------------- #

def main(args: Namespace):
    ratio_raw = compute_ratio()
    ratio_rounded = round(ratio_raw, 2)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(f"{ratio_rounded:.2f}")


if __name__ == "__main__":
    parser = ArgumentParser(description="Compute ratio of long-term debt to total contractual obligations using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    main(parser.parse_args())
