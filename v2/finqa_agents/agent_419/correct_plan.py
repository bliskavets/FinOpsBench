"""Step 4 – Correct plan using the first-stage tools

This script demonstrates the *reference* reasoning path an agent could follow
with the tools provided in ``tools.py``.  It is deliberately written in a very
simple, transparent style:

1. Use ``get_capex_for_segment_year`` twice to obtain the Corporate capital-
   expenditure values for 2015 and 2014.
2. Pass the collected list of numbers to the ``average`` tool to compute the
   arithmetic mean.
3. Persist the result (with a single decimal place, matching the expected
   formatting of the ground-truth answer) to the file given via ``--output``.

Running this script after the database has been generated will therefore write
"36.5" to the designated output file.
"""

from __future__ import annotations

import argparse
import sys

# Import the *public* tools we have declared in step 3 -----------------------
from tools import (
    get_capex_for_segment_year,
    average,
)


CORPORATE_SEGMENT = "Corporate"
TARGET_YEARS = [2015, 2014]  # newest to oldest (order is irrelevant for maths)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute average yearly Corporate cap-ex (in millions).")
    parser.add_argument("--output", required=True, help="Path to a file into which the answer string will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Gather the two required numbers via the appropriate tool calls
    # ---------------------------------------------------------------------
    amounts = [
        get_capex_for_segment_year(CORPORATE_SEGMENT, yr) for yr in TARGET_YEARS
    ]

    # ---------------------------------------------------------------------
    # 2. Compute their arithmetic mean (again via the exposed tool)
    # ---------------------------------------------------------------------
    avg_amount = average(amounts)

    # ---------------------------------------------------------------------
    # 3. Persist the answer in the requested format (single decimal place)
    # ---------------------------------------------------------------------
    answer_str = f"{avg_amount:.1f}"
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    sys.exit(main())
