import argparse
from typing import Dict, List, Tuple

# Import ONLY the tools exposed in the augmented layer – no direct SQL.
from tools_augmented import (
    list_revenue_categories_by_segment,
    fetch_variance_amount_by_category_id,
    round_to_nearest_five,
)

"""correct_plan_augmented.py
================================
Derive the percentage of the *retail* revenue‐change that is attributable
to the *Volume/Weather* variance, using the augmented tool-layer.

Logical route (multi-hop)
------------------------
1. Ask for the list of revenue-variance categories that belong to the
   "Retail" segment (tool: ``list_revenue_categories_by_segment``).  This
   returns *(category_id, name)* pairs – more than what we need.
2. From that list, pick out the two target categories – *Base Revenue*
   and *Volume/Weather* – and remember their *category_id*s.
3. For fiscal year 2007 query each variance amount via
   ``fetch_variance_amount_by_category_id`` using the identified ids.
4. Compute the share of the total retail change that comes from
   Volume/Weather:  (VW) / (BR + VW).
5. Round the resulting percentage to the nearest five percent with
   ``round_to_nearest_five``.
6. Emit the answer as a string with a trailing "%".
"""

FISCAL_YEAR_TARGET = 2007
TARGET_CATEGORY_NAMES = {"Base Revenue", "Volume/Weather"}

def solve() -> str:
    # ------------------------------------------------------------------
    # Step 1: pull all *retail* revenue categories’ (id, name) pairs.
    # ------------------------------------------------------------------
    retail_cats: List[Tuple[int, str]] = list_revenue_categories_by_segment("Retail")

    # Build a mapping name → id for quick lookup.
    name_to_id: Dict[str, int] = {name: cid for cid, name in retail_cats}

    # ------------------------------------------------------------------
    # Step 2: obtain category_ids for the two target names.
    # ------------------------------------------------------------------
    try:
        base_rev_id = name_to_id["Base Revenue"]
        vol_weath_id = name_to_id["Volume/Weather"]
    except KeyError as exc:
        raise RuntimeError("Required retail category not present in DB") from exc

    # ------------------------------------------------------------------
    # Step 3: fetch the 2007 variance amounts for both categories.
    # ------------------------------------------------------------------
    base_revenue = fetch_variance_amount_by_category_id(base_rev_id, FISCAL_YEAR_TARGET)
    volume_weather = fetch_variance_amount_by_category_id(vol_weath_id, FISCAL_YEAR_TARGET)

    # ------------------------------------------------------------------
    # Step 4: calculate the raw percentage share.
    # ------------------------------------------------------------------
    total_retail_change = base_revenue + volume_weather
    raw_pct = (volume_weather / total_retail_change) * 100.0

    # ------------------------------------------------------------------
    # Step 5: round to nearest 5-percent increment.
    # ------------------------------------------------------------------
    pct_rounded = round_to_nearest_five(raw_pct)

    # ------------------------------------------------------------------
    # Step 6: format answer.
    # ------------------------------------------------------------------
    return f"{pct_rounded}%"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percentage of revenue change due to Volume/Weather using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File to write the answer into")
    args = parser.parse_args()

    answer = solve()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
