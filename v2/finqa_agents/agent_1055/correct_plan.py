"""correct_plan.py
This script demonstrates a *reference* reasoning chain that an agent could
follow – expressed here as plain Python that calls the same high-level tools
that will later be available to the agent.

Question to solve (also given to the eventual agent):
    "What are the total undiscounted minimum capital lease obligations in
     millions without considering the assets under construction as of
     December 31, 2008?"

The economic logic is straightforward but requires two distinct pieces of
information that live in different logical places:
  1. The *total* undiscounted minimum capital-lease obligations (all years).
  2. The portion of that total that pertains to assets under construction as of
     31-Dec-2008 (foot-note (a)).

Tools exposed in tools.py provide exactly those two nuggets via different
functions.  The answer is therefore obtained in two hops:

    total_capital_lease   = get_total_capital_lease_obligations()      # 657
    construction_amount   = get_footnote_amount("assets_under_construction_2008")  # 335
    desired_answer        = total_capital_lease - construction_amount  # 322

The script below performs that calculation and writes the result to the path
passed in the `--output` CLI argument.  The evaluation harness expects the
answer as a *string*.
"""

from __future__ import annotations

import argparse

from tools import (
    get_total_capital_lease_obligations,
    get_footnote_amount,
)


def compute_answer() -> int:
    """Carry out the two-hop calculation described above and return an int."""

    # Hop 1 – aggregate figure
    total_capital = get_total_capital_lease_obligations()

    # Hop 2 – foot-note adjustment amount
    construction_component = get_footnote_amount("assets_under_construction_2008")
    if construction_component is None:
        raise RuntimeError("Foot-note figure for assets under construction is missing from DB")

    return total_capital - construction_component


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    answer = compute_answer()

    # Persist as plain text (no newline needed but harmless)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
