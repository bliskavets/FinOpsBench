#!/usr/bin/env python3
"""
correct_plan.py

Derives the answer to the question:
    "What is the average assets (in billions) for each of the firm's self-sponsored conduits?"

The logic intentionally goes through the high-level tools defined in tools.py so
that an agent observing this file can understand what sequence of tool calls is
necessary.

Steps
-----
1. Use `count_self_sponsored_conduits()` to learn how many conduits are relevant.
2. Use `get_reported_assets()` to obtain the firm-wide reported assets (in
   billions) for the latest fiscal year stored in the database.
3. Compute the average = reported_assets / number_of_conduits.
4. Round to one decimal place to mirror the format of the reference answer
   ("390.5").
5. Write the result to the path provided via the ``--output`` CLI argument.
"""

import argparse
from pathlib import Path

# Import the public tools
from tools import count_self_sponsored_conduits, get_reported_assets


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute average assets per self-sponsored conduit.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve required data through the provided tools
    # ------------------------------------------------------------------
    num_conduits = count_self_sponsored_conduits()
    reported_assets = get_reported_assets()  # defaults to most recent year

    # ------------------------------------------------------------------
    # 2. Compute the desired figure
    # ------------------------------------------------------------------
    if num_conduits == 0:
        raise RuntimeError("No self-sponsored conduits found – cannot compute average.")

    average_assets = reported_assets / num_conduits

    # Round to one decimal place as per reference solution
    answer_str = f"{average_assets:.1f}"

    # ------------------------------------------------------------------
    # 3. Persist the answer
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
