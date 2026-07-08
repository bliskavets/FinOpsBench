#!/usr/bin/env python3
"""correct_plan.py – Step 4
================================
Implements the *reference* reasoning chain that an agent is expected to
re-discover using the tools from tools.py.

Question to solve
-----------------
    How many total stock options were granted in 2014 and 2015 combined?

Strategy using only the exposed tool layer
-----------------------------------------
1. Ask the database (through the abstraction list_available_grant_years)
   which fiscal years are recorded.
2. Determine whether 2014 and 2015 are among them.  (They should be.)
3. For each of those two years call get_options_granted_for_year(year) to
   obtain the individual figures.
4. Add the two numbers via add_numbers so that the entire solution path is
   tool-based (even for the trivial arithmetic step).

The final numeric answer is written – as a **string** – to the file supplied
via the --output CLI argument.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Import the public tool layer (Step 3)
from tools import (
    list_available_grant_years,
    get_options_granted_for_year,
    add_numbers,
)

TARGET_YEARS = [2014, 2015]


def compute_total_via_tools() -> int:
    """Execute the multi-hop plan using the published tools."""

    # 1. Discover what years are available – guards against missing data.
    available_years = set(list_available_grant_years())

    missing = [y for y in TARGET_YEARS if y not in available_years]
    if missing:
        raise KeyError(f"Grant data for the following required years are missing: {missing}")

    # 2-3. Retrieve the option-grant counts per target year.
    values = [get_options_granted_for_year(y) for y in TARGET_YEARS]

    # 4. Aggregate using the provided arithmetic helper.
    total = values[0]
    for val in values[1:]:
        total = add_numbers(total, val)

    return total


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args(argv)

    answer_int = compute_total_via_tools()

    # Persist as plain text so the test harness can read it easily.
    Path(args.output).write_text(str(answer_int))


if __name__ == "__main__":
    main(sys.argv[1:])
