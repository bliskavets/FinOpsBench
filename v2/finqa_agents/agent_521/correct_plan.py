#!/usr/bin/env python
"""
correct_plan.py

Uses the abstractions defined in tools.py to obtain all pieces of data that
are required to compute the answer to the question:

    "What is the average number of shares per registered holder as of
     February 19, 2016?"

Plan (expressed in imperative Python steps)
------------------------------------------
1. Ask the `get_outstanding_shares` tool for the total shares outstanding on
   2016-02-19.
2. Ask the `get_registered_holder_count` tool for the number of registered
   holders on the same date.
3. Compute the arithmetic mean (shares ÷ holders) and round to the nearest
   whole number (the figures in the source are integers, therefore the result
   should also be an integer).
4. Write the result to the path supplied via the `--output` CLI argument so
   that the evaluation harness can pick it up.

No other hidden knowledge is used – all data are retrieved exclusively through
approved tools, mimicking what the future agent is expected to do.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools import (
    get_outstanding_shares,
    get_registered_holder_count,
)


SNAPSHOT_DATE = "2016-02-19"  # ISO-8601 string used by both tool calls


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2: acquire raw data via the provided tools.
    # ------------------------------------------------------------------
    total_shares = get_outstanding_shares(SNAPSHOT_DATE)
    holder_count = get_registered_holder_count(SNAPSHOT_DATE)

    if holder_count == 0:
        raise ZeroDivisionError("Registered holder count is zero; cannot compute average.")

    # ------------------------------------------------------------------
    # Step 3: compute the desired metric and round to the nearest integer.
    # ------------------------------------------------------------------
    average_per_holder = round(total_shares / holder_count)

    # ------------------------------------------------------------------
    # Step 4: persist the answer as plain text.
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(average_per_holder))


if __name__ == "__main__":
    main()
