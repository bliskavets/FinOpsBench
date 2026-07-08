#!/usr/bin/env python
"""
correct_plan_augmented.py

Step 7 – Ground-truth solution for the *augmented* environment.
It computes the answer to the question

    "what is the total value of restricted stock units outstanding at
     October 30 , 2010?"

The script is only allowed to interact with the database through the
public tool-layer implemented in *tools_augmented.py*.

Logical approach (multi-hop):
1. Retrieve every RSU *position_id* that is outstanding on 2010-10-30.
2. Filter those positions whose *description* explicitly begins with the
   phrase "restricted stock units outstanding" – this removes
   performance/phantom RSUs that are irrelevant for the question.
3. For the remaining position (there should be exactly one – id 1001):
   3a. Fetch the unit count.
   3b. Obtain every *valuation_id* linked to that position.
   3c. From those valuations pick the entry that
         • is denominated in USD, **and**
         • has valuation_date == "2010-10-30".
4. Multiply units × fair_value_per_share.
5. Round to a single decimal place (half-up) to mirror the reference
   answer format.
6. Persist result (plain string) to the file supplied via --output.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Dict

# Import public tools from the augmented toolkit
from tools_augmented import (
    get_rsu_position_ids_by_date,
    get_position_meta,
    get_units_for_position,
    get_valuation_ids_for_position,
    get_valuation_details,
    get_latest_usd_valuation_for_position,  # fallback convenience tool
)

TARGET_DATE = "2010-10-30"


# ---------------------------------------------------------------------------
# Helper routines implementing the reasoning steps
# ---------------------------------------------------------------------------

def _select_restricted_stock_position(position_ids: list[int]) -> Optional[int]:
    """Return the *position_id* that refers to restricted stock units."""
    for pid in position_ids:
        meta: Dict[str, str] | None = get_position_meta(pid)
        if meta is None:
            continue
        description = meta.get("description", "").lower()
        # The wording in the scenario is exact, so use a startswith test.
        if description.startswith("restricted stock units outstanding"):
            return pid
    return None


def _pick_relevant_usd_valuation(position_id: int) -> Optional[float]:
    """Return the USD fair-value per share for *position_id* on TARGET_DATE."""
    for vid in get_valuation_ids_for_position(position_id):
        details = get_valuation_details(vid)
        if not details:
            continue
        if (
            details["currency"].upper() == "USD"
            and details["valuation_date"] == TARGET_DATE
        ):
            return details["fair_value_per_share"]

    # Fallback: if no exact-date valuation found, take the latest USD one.
    return get_latest_usd_valuation_for_position(position_id)


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_total_value() -> str:
    # 1. Candidate positions on the target date
    candidate_positions = get_rsu_position_ids_by_date(TARGET_DATE)

    # 2. Select the position corresponding to standard restricted stock units
    rsu_position_id = _select_restricted_stock_position(candidate_positions)
    if rsu_position_id is None:
        raise RuntimeError("No restricted stock position found for target date")

    # 3. Retrieve units outstanding
    units = get_units_for_position(rsu_position_id)
    if units is None:
        raise RuntimeError("Unit count missing for position id {rsu_position_id}")

    # 4. Obtain relevant USD fair value per share
    fair_value = _pick_relevant_usd_valuation(rsu_position_id)
    if fair_value is None:
        raise RuntimeError("USD valuation not found for position id {rsu_position_id}")

    # 5. Compute total and round to one decimal place
    total_decimal = (Decimal(units) * Decimal(str(fair_value))).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP
    )
    return str(total_decimal)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute total value of RSUs outstanding on 2010-10-30 via augmented tool set")
    parser.add_argument("--output", required=True, help="Path to write the final answer string")
    args = parser.parse_args()

    answer_str = compute_total_value()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
