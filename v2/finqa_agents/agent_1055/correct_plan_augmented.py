"""correct_plan_augmented.py
Reference solution that navigates the *augmented* schema / tool-layer to
obtain the answer to the question:

    "What are the total undiscounted minimum capital lease obligations in
     millions without considering the assets under construction as of
     December 31, 2008?"

It demonstrates a valid multi-hop reasoning chain that an agent could follow
when armed only with the abstractions found in `tools_augmented.py`.

Hop-by-hop outline
------------------
1. Discover the total undiscounted minimum payments for the *capital* lease
   category via `get_total_obligations_for_category("capital")`.
2. Discover which foot-note items relate to that same category via
   `list_footnote_items_for_category("capital")`; filter for the specific
   identifier that mentions assets under construction.
3. Retrieve the numeric amount of that foot-note with
   `get_footnote_amount(item)`.
4. Subtract (1) – (3) → final answer.

The script exposes a standard CLI (`--output <file>`) expected by the
benchmark harness and writes the answer as a *string*.
"""
from __future__ import annotations

import argparse

from tools_augmented import (
    get_total_obligations_for_category,
    list_footnote_items_for_category,
    get_footnote_amount,
)


TARGET_CATEGORY = "capital"
AUC_IDENTIFIER = "assets_under_construction_2008"  # expected in foot-note list


def compute_answer() -> int:
    """Perform the 4-step chain outlined in the module docstring."""

    # Step 1 – aggregate amount for capital leases
    total_capital = get_total_obligations_for_category(TARGET_CATEGORY)

    # Step 2 – discover which foot-note(s) apply to that category
    footnote_items = list_footnote_items_for_category(TARGET_CATEGORY)
    if AUC_IDENTIFIER not in footnote_items:
        raise RuntimeError(
            f"Required foot-note '{AUC_IDENTIFIER}' not associated with category"
        )

    # Step 3 – numeric value of the adjustment
    construction_amt = get_footnote_amount(AUC_IDENTIFIER)
    if construction_amt is None:
        raise RuntimeError("Foot-note amount missing in DB – data integrity error")

    # Step 4 – subtract to exclude assets under construction
    return total_capital - construction_amt  # should equal 322


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path of file where the answer will be written"
    )
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()