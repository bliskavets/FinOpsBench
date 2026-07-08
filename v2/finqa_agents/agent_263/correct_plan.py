#!/usr/bin/env python3
"""
correct_plan.py

Uses the public tool functions defined in ``tools.py`` to replicate—step by
step—the reasoning necessary to answer the question:

    "What is the percentage increase in gross carrying amount from the
     beginning of 2015 to the end of 2016?"

The solution path deliberately mirrors how an agent should behave:

1. Retrieve the goodwill gross carrying amount at 2015-01-03 (the beginning of
   2015) using ``get_goodwill_balance_on``.
2. Retrieve the goodwill gross carrying amount at 2016-12-31 (the end of 2016)
   using the same tool.
3. Feed the two raw numbers into ``compute_percentage_change`` to obtain the
   percentage increase, formatted with one decimal place and the percent sign.

Finally, persist the answer to the path supplied via ``--output``.
"""

import argparse
from pathlib import Path

# Import the tools the agent will eventually rely on
from tools import get_goodwill_balance_on, compute_percentage_change

# ---------------------------------------------------------------------------
# Main deterministic solver
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1: fetch starting balance (beginning of 2015)
    start_balance = get_goodwill_balance_on("2015-01-03")

    # Step 2: fetch ending balance (end of 2016)
    end_balance = get_goodwill_balance_on("2016-12-31")

    # Step 3: compute percentage increase
    answer = compute_percentage_change(start_balance, end_balance, decimals=1)

    # Write result
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
