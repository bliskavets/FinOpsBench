"""correct_plan.py
Uses the high-level tools defined in tools.py to compute the share of total
inventories represented by the "raw materials and packaging" category for the
fiscal year 2007.  The script is purely deterministic and does **not** rely on
any LLM.  It should be executed via

    python correct_plan.py --output path_to_output_file

and will write the formatted answer (e.g. "49%") to the provided path.
"""

from __future__ import annotations

import argparse

# Import the public tools that have been exposed for agent usage.
from tools import (
    get_inventory_amount,
    get_total_inventory,
    calculate_percentage,
    format_percentage,
)


# ---------------------------------------------------------------------------
# Core logic – encapsulated in a function so that both the CLI entry-point and
# potential unit tests can reuse it easily.
# ---------------------------------------------------------------------------

def compute_answer() -> str:
    """Derive the requested percentage using the available abstractions."""
    year = 2007

    # 1. Retrieve the figure for the category of interest.
    raw_materials = get_inventory_amount(year, "raw_materials_and_packaging")

    # 2. Retrieve the total inventory figure for the same fiscal year.
    total_inventory = get_total_inventory(year)

    # 3. Compute the raw percentage.
    raw_pct = calculate_percentage(raw_materials, total_inventory)

    # 4. Format according to common financial-report presentation: nearest int.
    formatted = format_percentage(raw_pct, rounding="nearest_int")

    return formatted


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute 2007 inventory share of raw materials & packaging (correct plan).")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_answer()

    # Persist the answer so that evaluation scripts can pick it up.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)

    # Also print to stdout for interactive runs.
    print(answer)


if __name__ == "__main__":
    main()
