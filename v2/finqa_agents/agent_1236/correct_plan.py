import argparse
from tools import (
    get_investing_cash_used,
    get_change_in_investing_cash_used,
    subtract,
)

"""
correct_plan.py
================
Derive the answer to the question:
    "What was cash used by investing activities in 2010 in millions?"

Strategy (multi-hop, exercising the available tools)
---------------------------------------------------
1. Obtain the 2011 net cash used for investing activities.
2. Obtain the *increase* from 2010 → 2011.
3. Subtract that increase from the 2011 value to back-out the 2010 value.

The above requires exactly three tool calls, encouraging an agent to plan a
short reasoning chain instead of fetching the 2010 number directly.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step-1: cash used in 2011
    cash_2011 = get_investing_cash_used(2011)  # → 587.0

    # Step-2: year-over-year change (increase) between 2010 and 2011
    increase_11_vs_10 = get_change_in_investing_cash_used(2011, 2010)  # → 122.0

    # Step-3: 2010 amount = 2011 amount – increase
    cash_2010 = subtract(cash_2011, increase_11_vs_10)  # → 465.0

    # Write answer (integer form, since values are in whole millions)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(int(cash_2010)))


if __name__ == "__main__":
    main()
