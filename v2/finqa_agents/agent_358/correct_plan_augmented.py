import argparse
import sys
from typing import List

from tools_augmented import (
    list_available_plans,
    get_plan_id,
    list_asset_classes,
    get_asset_class_id,
    get_allocation_percent,
    calculate_percent_change,
)


# ---------------------------------------------------------------------------
# Helper logic specific to this task (kept separate so that the top-level
# `main` remains very short and readable).
# ---------------------------------------------------------------------------

def _select_plan_id() -> int:
    """Return the plan_id that corresponds to the qualified defined-benefit
    pension plan mentioned in the narrative.

    The approach is deliberately *discovery-based*: we first list all plan
    names present in the DB and then pick the one whose name contains the
    keywords "defined-benefit" and "pension".  This makes the path
    multi-hop and therefore closer to what an agent would need to do.
    """
    plans: List[str] = list_available_plans()
    target_keywords = ("defined-benefit", "pension")

    for plan_name in plans:
        lower = plan_name.lower()
        if all(kw in lower for kw in target_keywords):
            return get_plan_id(plan_name)

    raise ValueError("Unable to identify the qualified defined-benefit pension plan in the DB.")


def _select_asset_class_id() -> int:
    """Identify the asset_class_id for the row labelled "debt securities"."""
    asset_classes: List[str] = list_asset_classes()  # no category filter on purpose
    for asset_name in asset_classes:
        if asset_name.lower() == "debt securities":
            return get_asset_class_id(asset_name)

    raise ValueError("Asset class 'debt securities' not found in DB.")


# ---------------------------------------------------------------------------
# Main entry point – orchestrates the helper tools to compute the answer.
# ---------------------------------------------------------------------------

def main(output_path: str, db_path: str = "synthetic_finance.db") -> None:
    # 1) Identify the numeric keys we need.
    plan_id = _select_plan_id()
    asset_class_id = _select_asset_class_id()

    # 2) Fetch the allocation percentages for 2018 and 2017.
    pct_2018 = get_allocation_percent(plan_id, 2018, asset_class_id, db_path=db_path)
    pct_2017 = get_allocation_percent(plan_id, 2017, asset_class_id, db_path=db_path)

    # 3) Compute the percent change year-over-year.
    increase = calculate_percent_change(pct_2018, pct_2017)

    # 4) Round to the nearest integer because the question expects a whole-percent answer.
    answer = f"{round(increase)}%"

    # 5) Persist the answer for the evaluation harness.
    with open(output_path, "w") as f:
        f.write(answer)


# ---------------------------------------------------------------------------
# CLI glue
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percent increase in debt securities allocation (augmented DB).")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    parser.add_argument("--db_path", default="synthetic_finance.db", help="Path to the augmented SQLite DB.")
    args = parser.parse_args()

    try:
        main(args.output, db_path=args.db_path)
    except Exception as exc:
        sys.stderr.write(str(exc) + "\n")
        sys.exit(1)