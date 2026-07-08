import argparse
from typing import Optional

from tools_augmented import (
    search_items_by_keyword,
    get_item_id,
    get_year_id,
    get_metric_value,
    compute_percentage_change,
)


TARGET_ITEM_NAME = "adjustments to valuation allowances"
YEARS = (2011, 2012)


def _resolve_exact_item_id() -> Optional[int]:
    """Return the item_id for the *exact* TARGET_ITEM_NAME.

    The augmented DB contains many rows with similar wording.  We try an
    exact match first via ``get_item_id``; if that fails, fall back to a
    keyword search and pick the entry that matches case-insensitively.
    """
    # 1) Attempt direct exact match
    item_id = get_item_id(TARGET_ITEM_NAME)
    if item_id is not None:
        return item_id

    # 2) Fallback: keyword search then filter for exact textual equality
    candidates = search_items_by_keyword("adjustments to valuation allowances")
    for cand_id, cand_name in candidates:
        if cand_name.lower() == TARGET_ITEM_NAME.lower():
            return cand_id
    # If still not found, return None
    return None


def _format_pct(pct: float) -> str:
    """Format float percentage nicely (e.g., 50.0 -> "50%", 12.34 -> "12.34%")"""
    return f"{int(round(pct))}%" if abs(pct - round(pct)) < 1e-8 else f"{pct:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve the internal identifiers we need
    # ------------------------------------------------------------------
    item_id = _resolve_exact_item_id()
    if item_id is None:
        raise RuntimeError("Failed to resolve item_id for the target item name")

    year_ids = []
    for yr in YEARS:
        year_id = get_year_id(yr)
        if year_id is None:
            raise RuntimeError(f"Year {yr} not present in database")
        year_ids.append(year_id)

    # ------------------------------------------------------------------
    # 2. Fetch the numeric values for the two years
    # ------------------------------------------------------------------
    val_2011 = get_metric_value(item_id, year_ids[0])
    val_2012 = get_metric_value(item_id, year_ids[1])

    if val_2011 is None or val_2012 is None:
        raise RuntimeError("Could not retrieve metric values for the target item")

    # ------------------------------------------------------------------
    # 3. Calculate the percentage change
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(val_2011, val_2012)

    # ------------------------------------------------------------------
    # 4. Produce final formatted answer and persist
    # ------------------------------------------------------------------
    answer = _format_pct(pct_change)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()