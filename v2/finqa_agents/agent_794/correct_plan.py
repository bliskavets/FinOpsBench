"""correct_plan.py

This script implements the *reference* (ground-truth) solution for the
question:
    "What is the percentage change in the balance of allowance for doubtful
    accounts receivable during 2015?"

It relies **exclusively** on the public API provided in `tools.py` so that any
agent trying to answer the same question must be able to reproduce the exact
sequence of tool calls (or an equivalent one).
"""

import argparse

from tools import (
    fetch_begin_balance_for_period,
    fetch_end_balance_for_period,
    calculate_percentage_change,
)


def main(output_path: str):
    """Compute the correct answer and persist it to *output_path*."""
    # 1. Select the period that corresponds to fiscal year 2015.  
    #    In the provided schedule, the fiscal year that *ended* on
    #    "January 3 2015" represents results **during** 2015.
    period_2015 = "january 3 2015"

    # 2. Retrieve beginning and ending balances (in thousands of USD).
    begin_balance = fetch_begin_balance_for_period(period_2015)
    end_balance = fetch_end_balance_for_period(period_2015)

    # 3. Calculate the percentage change and format the answer.
    pct_change = calculate_percentage_change(begin_balance, end_balance)
    answer = f"{pct_change}%"

    # 4. Persist to disk so that the evaluation harness can read it.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()
    main(args.output)
