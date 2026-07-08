"""correct_plan_augmented.py
Derives the percentage share of *raw materials & packaging* in total
inventories for fiscal year 2007 **within the augmented environment**.

The script purposely follows a *multi-hop* reasoning path that mirrors what a
competent agent is expected to do when only the high-level abstractions from
*tools_augmented.py* are available:

1.   Pull the fine-grained *breakdown* lines for the category of interest.
2.   Aggregate those lines to obtain the headline figure (numerator).
3.   Fetch the *total* inventories amount for 2007 (denominator).
4.   Convert the two values into a percentage.
5.   Format the result the way financial statements typically show it – as a
     whole-number percent.

Run via::

    python correct_plan_augmented.py --output path/to/answer.txt

The answer will be written to the provided path and also printed to stdout for
convenience.
"""

from __future__ import annotations

import argparse
from typing import List, Tuple

# Toolbox imports (ONLY those officially exported)
from tools_augmented import (
    get_category_breakdown,
    sum_amounts,
    get_total_inventory,
    calculate_percentage,
    format_percentage,
)


# ---------------------------------------------------------------------------
# Core deterministic logic
# ---------------------------------------------------------------------------

def compute_answer() -> str:
    """Return the requested percentage for fiscal year 2007 as a string."""
    year = 2007
    target_category = "raw_materials_and_packaging"

    # Step 1 – obtain the granular breakdown for the target category.
    breakdown: List[Tuple[str, float]] = get_category_breakdown(year, target_category)
    if not breakdown:
        raise RuntimeError(
            f"No breakdown data returned for category '{target_category}' in {year}."
        )

    # Step 2 – aggregate the sub-amounts to reconstruct the headline figure.
    sub_amounts = [amount for _sub, amount in breakdown]
    raw_materials_total = sum_amounts(sub_amounts)

    # Step 3 – retrieve total inventories for the same fiscal year.
    total_inventories = get_total_inventory(year)

    # Step 4 – compute the percentage.
    pct = calculate_percentage(raw_materials_total, total_inventories)

    # Step 5 – human-friendly formatting (nearest integer percent).
    formatted = format_percentage(pct, rounding="nearest_int")
    return formatted


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute raw materials & packaging share of inventories (augmented DB)."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written."
    )
    args = parser.parse_args()

    answer = compute_answer()

    # Persist answer for evaluation harness.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)

    # Echo to stdout for manual runs.
    print(answer)


if __name__ == "__main__":
    main()
