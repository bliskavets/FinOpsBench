#!/usr/bin/env python
"""
correct_plan_augmented.py

Ground-truth implementation that solves the task *against the augmented
synthetic environment* (database + tools) so that the evaluation harness has
an authoritative reference answer.

Question to solve
-----------------
What is the average number of shares per registered holder as of
February 19, 2016?

How this script reaches the answer
----------------------------------
1. It calls `compute_outstanding_shares()` from tools_augmented.py to obtain
   the *common shares outstanding* for 2016-02-19.  Internally that helper
   pulls the "issued" and "treasury" quantities from the `share_issuance`
   table and subtracts them – this constitutes the first reasoning hop.
2. It calls `get_registered_holder_count()` (same module) to fetch the number
   of *registered* holders for the same date – the second hop.
3. It divides the two numbers and rounds to the nearest whole share to obtain
   the desired metric (average shares per registered holder).
4. Finally, it writes the answer as plain text to the path supplied via the
   --output CLI flag so the evaluation framework can compare it with the
   agent’s response.

The script purposefully makes no assumptions about the outcome; if the
underlying data in the database were to change, the result would adjust
accordingly.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    compute_outstanding_shares,
    get_registered_holder_count,
)

# The snapshot date is fixed by the scenario description.
SNAPSHOT_DATE = "2016-02-19"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the computed answer will be written as plain text.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2: retrieve the raw figures via the approved abstraction
    #             layer (tools_augmented).
    # ------------------------------------------------------------------
    outstanding = compute_outstanding_shares(SNAPSHOT_DATE)
    holder_count = get_registered_holder_count(SNAPSHOT_DATE)

    if holder_count == 0:
        raise ZeroDivisionError("Holder count is zero; average undefined.")

    # ------------------------------------------------------------------
    # Step 3: compute the average and round to the nearest whole number.
    # ------------------------------------------------------------------
    average_per_holder = round(outstanding / holder_count)

    # ------------------------------------------------------------------
    # Step 4: persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(average_per_holder))


if __name__ == "__main__":
    main()
