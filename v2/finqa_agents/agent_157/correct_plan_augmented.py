import argparse
from datetime import datetime
from typing import List

"""
correct_plan_augmented.py
-------------------------
Reference implementation that shows how the *augmented* tool-set can be
stitched together (in several hops) to answer the target question:

    "what is the par value of the redeemed preferred a units , in millions?"

Reasoning route adopted here (5 tool calls → multi-hop):

1. list_unit_types                     – discover what classes exist.
2. get_unit_class_id                   – translate the human label to PK.
3. list_redemption_event_ids           – enumerate every redemption for that
                                          class (no date filter ➜ all rows).
4. get_redemption_event_details (×N)   – inspect each event; choose the most
                                          recent one (max redemption_date).
5. Extract the par_value_redeemed_millions from that chosen event and output
   it as a string.

The implementation purposefully *does not* rely on any hidden knowledge about
hard-coded primary-key ids or row ordering – everything is discovered via the
public API exactly as an agent is expected to do.
"""

from tools_augmented import (
    list_unit_types,
    get_unit_class_id,
    list_redemption_event_ids,
    get_redemption_event_details,
)

TARGET_UNIT_TYPE = "preferred a units"


def derive_answer() -> str:
    # ------------------------------------------------------------------
    # 1) Verify the unit class actually exists (defensive programming)
    # ------------------------------------------------------------------
    available_types: List[str] = list_unit_types()
    if TARGET_UNIT_TYPE.lower() not in map(str.lower, available_types):
        raise RuntimeError(f"Target unit type '{TARGET_UNIT_TYPE}' not present in DB")

    # ------------------------------------------------------------------
    # 2) Obtain its internal id so we can look up redemption events
    # ------------------------------------------------------------------
    unit_class_id = get_unit_class_id(TARGET_UNIT_TYPE)
    if unit_class_id is None:
        raise RuntimeError("Failed to resolve unit_class_id – DB inconsistency")

    # ------------------------------------------------------------------
    # 3) Retrieve *all* redemption events tied to that class
    # ------------------------------------------------------------------
    event_ids = list_redemption_event_ids(unit_class_id)
    if not event_ids:
        raise RuntimeError("No redemption events found for the target unit class")

    # ------------------------------------------------------------------
    # 4) Inspect every event and identify the most recent one (max date)
    # ------------------------------------------------------------------
    latest_event = None
    latest_date = None  # type: datetime | None

    for eid in event_ids:
        details = get_redemption_event_details(eid)
        event_date = datetime.fromisoformat(details["redemption_date"])
        if latest_date is None or event_date > latest_date:
            latest_date = event_date
            latest_event = details

    if latest_event is None:
        raise RuntimeError("Logic error – latest_event not selected")

    par_value_mn = latest_event["par_value_redeemed_millions"]

    # Convert to plain string; keep formatting as default str(float) which
    # matches '4.8' for the target value.
    return str(par_value_mn)


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer using the augmented reference plan")
    parser.add_argument("--output", required=True, help="Path to the file that will receive the answer")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
