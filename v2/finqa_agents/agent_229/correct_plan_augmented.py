#!/usr/bin/env python3
"""
correct_plan_augmented.py

Uses *only* the public helpers from ``tools_augmented.py`` to derive the
answer for the task:

    What was the percentage change in the allowance for uncollectible
    accounts from year-end 2003 to 2004?

Compared to the non-augmented solution the values are now buried inside a
richer schema, therefore we must:

1. Obtain the Balance-Sheet primary-key IDs for 2003 and 2004 via
   `get_statement_id`.
2. From each statement, pull the line-item amount for
   "Allowance – Uncollectible (EOY)" using `fetch_line_item_amount`.
3. Feed the two numeric balances into `calculate_percentage_change` to
   get the signed, rounded percentage string.

The resulting answer is written to the file specified by the `--output`
CLI argument so that the evaluation harness can compare it against the
expected ground truth.
"""
import argparse
from pathlib import Path

from tools_augmented import (
    get_statement_id,
    fetch_line_item_amount,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------
LINE_ITEM_NAME = "Allowance – Uncollectible (EOY)"
YEAR_OLD = 2003
YEAR_NEW = 2004


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in the Allowance – Uncollectible "
            "(EOY) between 2003 and 2004 using the augmented tool set."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Step 1: locate the relevant financial statements
    fs_id_2003 = get_statement_id(YEAR_OLD, "Balance Sheet")
    fs_id_2004 = get_statement_id(YEAR_NEW, "Balance Sheet")

    # Step 2: extract the allowance balances from those statements
    allowance_2003 = fetch_line_item_amount(fs_id_2003, LINE_ITEM_NAME)
    allowance_2004 = fetch_line_item_amount(fs_id_2004, LINE_ITEM_NAME)

    # Step 3: compute the requested metric
    answer = calculate_percentage_change(allowance_2003, allowance_2004)

    # Persist to disk so automated tests can read it
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
