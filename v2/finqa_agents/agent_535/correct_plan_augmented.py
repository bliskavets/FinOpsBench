"""correct_plan_augmented.py

Derive the answer to the benchmark question:
    "In 2018 what was the net discretionary company contribution after the
    participant forfeitures?"

This version operates on the **augmented** normalised database via
`tools_augmented.py`.  The necessary reasoning chain is:

1. Resolve the textual labels – "Savings Plan", "Discretionary Company
   Contribution", "Participant Forfeitures" – into their respective IDs by
   calling `find_plan_type_id` and `find_category_id` (2 hops).
2. Fetch the 2018 domestic amounts for each category through
   `get_amount_by_ids` (2 additional hops).
3. Compute the net figure (1 hop).

Total: 5 distinct tool-assisted operations, ensuring a non-trivial solution
path.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    find_plan_type_id,
    find_category_id,
    get_amount_by_ids,
)

# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_net_discretionary_contribution(
    year: int = 2018,
    plan_name: str = "Savings Plan",
    country: str = "domestic",
) -> float:
    """Return the **net** discretionary company contribution for *year*.

    Net = discretionary contribution – participant forfeitures.
    """

    # Step 1 – resolve dimension IDs
    plan_type_id = find_plan_type_id(plan_name)
    disc_cat_id = find_category_id("Discretionary Company Contribution")
    forfeiture_cat_id = find_category_id("Participant Forfeitures")

    # Step 2 – fetch amounts from the fact table
    disc_amount = get_amount_by_ids(year, plan_type_id, disc_cat_id, country)
    forfeiture_amount = get_amount_by_ids(
        year, plan_type_id, forfeiture_cat_id, country
    )

    # Step 3 – compute net amount
    return disc_amount - forfeiture_amount


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    net_2018 = compute_net_discretionary_contribution()

    # Disclosure precision is to one decimal place (millions). Strip trailing
    # zeros and decimal point if unnecessary so that 0.90 → "0.9".
    answer_str = f"{net_2018:.1f}".rstrip("0").rstrip(".")

    Path(output_path).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the 2018 net discretionary company contribution using the augmented tools.",
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    main(args.output)
