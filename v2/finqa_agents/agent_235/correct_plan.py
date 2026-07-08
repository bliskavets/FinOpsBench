"""Correct (reference) plan that solves the task **only via the
abstracted tools defined in tools.py**.  No direct SQL nor any hard-coded
values from the narrative are used here so that this script remains a
faithful example for agents to emulate.

The script does three very simple things:
1. Fetch the valuation-allowance balances for fiscal-year 2013 and 2015
   by calling the dedicated helper tool `get_valuation_allowance_balance`.
2. Compute the signed delta (2015 − 2013).
3. Turn that numeric delta into the required human-readable phrase with
   the helper tool `craft_change_phrase` and write the result to the file
   given via `--output`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

# Import exactly the subset of tools that are needed to build the answer.
from tools import (
    get_valuation_allowance_balance,
    craft_change_phrase,
)

# ---------------------------------------------------------------------------
# Helper (internal)
# ---------------------------------------------------------------------------

def _compute_change(start_year: int, end_year: int) -> str:
    """Return the formatted change phrase between the two given years."""
    start_balance = get_valuation_allowance_balance(start_year)
    end_balance = get_valuation_allowance_balance(end_year)
    delta = end_balance - start_balance
    return craft_change_phrase(delta)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple imperative name is fine
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer to")
    args = parser.parse_args()

    answer = _compute_change(2013, 2015)
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
