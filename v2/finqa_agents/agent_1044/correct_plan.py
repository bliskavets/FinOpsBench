"""Correct plan to solve the task using the previously defined tools.

The script must be executed as:
python correct_plan.py --output <output_file>

It imports abstractions from tools.py (which in turn talks to the SQLite DB)
and follows these steps:
1. Fetch net-revenue figures for 2015 and 2016 using the appropriate tool.
2. Compute the percentage change via another tool.
3. Format the result with two decimal places followed by a percent sign.
4. Persist the answer to the provided --output path.
"""

import argparse
from pathlib import Path

from tools import get_net_revenue, compute_percent_change


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in net revenue from 2015 to 2016 using tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the required data via tools.
    # ------------------------------------------------------------------
    net_2015 = get_net_revenue(2015)
    net_2016 = get_net_revenue(2016)

    # ------------------------------------------------------------------
    # Step 2: Compute percent change through the dedicated helper tool.
    # ------------------------------------------------------------------
    percent_change = compute_percent_change(net_2015, net_2016, rounding=2)

    # ------------------------------------------------------------------
    # Step 3: Format and persist the answer.
    # ------------------------------------------------------------------
    answer = f"{percent_change:.2f}%"  # Expected format e.g. 6.01%

    out_path = Path(args.output)
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
