#!/usr/bin/env python3
"""
correct_plan_augmented.py

Deterministic solver that follows the *same* reasoning path an LLM agent is
expected to discover in the **augmented** environment.  It deliberately walks
through several tool calls so the evaluation harness can verify that a valid
multi-hop chain exists using only the public API exposed in
``tools_augmented.py``.

Steps followed
--------------
1. Discover the canonical company name for Cadence via ``list_companies``.
2. Retrieve the opening goodwill balance for fiscal-year 2015 with
   ``get_goodwill_opening_balance``.
3. Retrieve the closing goodwill balance for fiscal-year 2016 with
   ``get_goodwill_closing_balance``.
4. Compute the percentage change between the two amounts using
   ``compute_percentage_change``.
5. Persist the resulting string (e.g. "3.4%") to the path provided by
   ``--output``.

The code does *not* rely on any internal knowledge of the database structure
beyond what the tools expose, thereby mirroring the constraints placed on an
agentic model.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

# Import the tool suite the agent will have access to
from tools_augmented import (
    list_companies,
    get_goodwill_opening_balance,
    get_goodwill_closing_balance,
    compute_percentage_change,
)


# ---------------------------------------------------------------------------
# Helper: locate Cadence company name programmatically
# ---------------------------------------------------------------------------

def _find_cadence_name(candidates: List[str]) -> str:
    """Return the element from *candidates* that refers to Cadence.

    We purposely avoid hard-coding the exact spelling to emulate the lookup an
    agent would have to perform after seeing the scenario description.
    """
    lowered = {name.lower(): name for name in candidates}
    for key in lowered:
        if "cadence" in key and "design" in key:
            return lowered[key]
    raise ValueError("Cadence company name not found in the list of companies.")


# ---------------------------------------------------------------------------
# Main deterministic solution path
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Identify the precise company name used in the DB
    company_name = _find_cadence_name(list_companies())

    # 2. Opening balance at the *beginning* of 2015 (snapshot_type='opening')
    opening_2015 = get_goodwill_opening_balance(company_name, 2015)

    # 3. Closing balance at the *end* of 2016 (snapshot_type='closing')
    closing_2016 = get_goodwill_closing_balance(company_name, 2016)

    # 4. Compute percentage increase (one decimal place)
    answer = compute_percentage_change(opening_2015, closing_2016, decimals=1)

    # 5. Persist answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
