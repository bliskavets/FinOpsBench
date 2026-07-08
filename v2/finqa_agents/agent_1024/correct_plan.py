#!/usr/bin/env python3
"""
correct_plan.py

This script shows *how* an LLM-driven agent is expected to combine the
previously exposed tools to answer the question:

    "What was the percentage change in rent expenses included in selling, general
     and administrative expense from 2014 to 2015?"

It relies **only** on the public API offered in tools.py – exactly what the
future agent will have access to – and therefore documents the reference
solution path that should be discovered by the agent.

The logic in `main()` is deliberately straightforward: fetch the two numbers
through the data-retrieval tools and feed them into the arithmetic helper that
formats the percentage string.  Finally the result is persisted to the path
supplied via `--output`.

Running this file requires that the synthetic database (`synthetic_finance.db`)
has already been generated (via `synthetic_db_generator.py`).
"""

from __future__ import annotations

import argparse
from pathlib import Path

# Import the public tools that an agent will also use
from tools import (
    get_rent_expense,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Reference plan implementation
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in SG&A rent expense from 2014 to 2015 using the task tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer string (e.g. '41%').")
    args = parser.parse_args()

    # 1. Retrieve the two required data points
    rent_2014 = get_rent_expense(2014)  # returns a float (millions USD)
    rent_2015 = get_rent_expense(2015)

    # 2. Compute the percentage change (rounded to 0 decimals as in the disclosure)
    answer = calculate_percentage_change(rent_2014, rent_2015)

    # 3. Persist the answer so that the evaluation harness can pick it up
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
