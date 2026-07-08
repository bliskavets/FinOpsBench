"""Step 7 – Reference solution for the *augmented* environment

This script demonstrates how an *ideal* agent could obtain the final answer
using ONLY the public tools given in ``tools_augmented.py``.

Required answer
---------------
Average yearly capital-expenditure for the *Corporate* segment over 2015 and
2014 (in millions).  From the augmented database we have:
    2015 → base 30  +  (-5 reimbursement) = 25
    2014 → base 50  +  (-2 reimbursement) = 48
Arithmetic mean → (25 + 48) / 2 = 36.5

Reasoning path implemented here
--------------------------------
1. ``compute_net_capex("Corporate", 2015)``  –> 25.0
2. ``compute_net_capex("Corporate", 2014)``  –> 48.0
3. ``average([25.0, 48.0])``                    –> 36.5

The code below wires these steps together and writes the resulting number
(with a single decimal place) to the file given via ``--output``.
"""

from __future__ import annotations

import argparse
import sys

# Import ONLY the public tools we have exposed for the augmented environment
from tools_augmented import (
    compute_net_capex,
    average,
)

###############################################################################
# Constants                                                                   #
###############################################################################

SEGMENT_NAME = "Corporate"
YEARS = [2015, 2014]  # The two most recent years referenced in the scenario

###############################################################################
# Main implementation                                                          #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the average yearly Corporate cap-ex (in millions) "
                    "using the augmented tool set."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer should be written as plain text",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Gather net (base + adjustments) cap-ex figures for each target year
    # ---------------------------------------------------------------------
    amounts = [compute_net_capex(SEGMENT_NAME, yr) for yr in YEARS]

    # ---------------------------------------------------------------------
    # Compute their arithmetic mean
    # ---------------------------------------------------------------------
    avg_amount = average(amounts)

    # ---------------------------------------------------------------------
    # Persist the answer (single decimal place) to the requested output path
    # ---------------------------------------------------------------------
    answer_str = f"{avg_amount:.1f}"
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    sys.exit(main())