#!/usr/bin/env python3
"""
correct_plan.py
---------------
Reference (ground-truth) implementation for answering the question

    "What was the percent of the change in the unrecognized tax benefits from 2008 to 2009?"

The script MUST use only the public tools exposed in tools.py, thereby mirroring the
multi-step reasoning an autonomous agent is expected to perform:

1. Retrieve the year-end balances for 2008 and 2009 via `get_unrecognized_tax_benefit_balance`.
2. Pass the two figures to `compute_percentage_change` to obtain the raw percentage.
3. Convert the raw float into a human-readable percentage string with `format_as_percent`.
4. Persist the answer at the location indicated by the `--output` CLI argument.

Nothing in this file is hard-coded to the final answer – if the underlying synthetic
DB changes, the script will still yield the correct result as long as the tools
behave consistently with their contracts.
"""

import argparse
from pathlib import Path

# Import the domain-level helper tools
from tools import (
    get_unrecognized_tax_benefit_balance,
    compute_percentage_change,
    format_as_percent,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percent change 2008→2009 for unrecognised tax benefits")
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Step 1: Fetch the needed raw numbers
    # ------------------------------------------------------------
    balance_2008 = get_unrecognized_tax_benefit_balance(2008)
    balance_2009 = get_unrecognized_tax_benefit_balance(2009)

    # ------------------------------------------------------------
    # Step 2: Compute percentage change (negative value indicates decrease)
    # ------------------------------------------------------------
    percent_change = compute_percentage_change(previous_value=balance_2008, current_value=balance_2009)

    # ------------------------------------------------------------
    # Step 3: Format for presentation (one decimal place, trailing "%")
    # ------------------------------------------------------------
    answer = format_as_percent(percent_change, decimals=1)

    # ------------------------------------------------------------
    # Step 4: Persist the answer so the grading script can read it
    # ------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")

if __name__ == "__main__":
    main()
