"""correct_plan_augmented.py
--------------------------------------------------
Ground-truth solution for the *augmented* synthetic
environment.  Answers the question:
    "What is the total amount guaranteed by the parent company in 2016?"

It relies EXCLUSIVELY on the public tools exported from
`tools_augmented.py`.  The minimal reasoning chain is:
    1. Retrieve all guarantee record IDs for 2016 that have
       `is_parent = 1` (parent-company guarantees).
    2. For each ID, obtain the monetary amount.
    3. Sum the amounts.

The resulting total is written to the file supplied via
`--output` as plain text.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

# Import ONLY the public-facing tools from the augmented toolkit
from tools_augmented import (
    get_parent_guarantee_ids,
    get_guarantee_amount_by_id,
    get_guarantee_type_name,  # Imported for completeness / potential logging
)

###############################################################################
# Core deterministic computation                                              #
###############################################################################

def compute_total_parent_guarantees(year: int) -> float:
    """Return the total parent-company guarantees (in millions USD) for *year*."""
    ids: List[int] = get_parent_guarantee_ids(year)
    if not ids:
        raise ValueError(
            f"No parent-company guarantee rows found for year {year}. Database may be corrupted."
        )

    total = 0.0
    for gid in ids:
        amount = get_guarantee_amount_by_id(gid)
        # Defensive: ensure we captured a valid amount
        if amount is None:
            raise RuntimeError(f"Missing amount for guarantee_id={gid}")
        total += amount

        # (Optional) – we fetch the textual type just to exercise another tool;
        # this has no impact on the numeric result but demonstrates multi-tool
        # interaction for agent evaluation.
        _ = get_guarantee_type_name(gid)

    return total

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute total parent-company guarantees for 2016 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    answer = compute_total_parent_guarantees(2016)

    # Persist as raw text so the grader can compare easily.
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
