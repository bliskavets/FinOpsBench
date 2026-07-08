#!/usr/bin/env python3
"""
correct_plan.py
----------------
This script demonstrates the *reference* chain-of-thought the agent is
supposed to discover when the environment is solved through tool calls.

It purposely employs ONLY the public helpers defined in *tools.py* – no direct
SQL, no hard-coding of the numeric answer.  The logic is exactly the same an
agent should follow:
    1. Fetch the two relevant debt figures for fiscal-year 2006 via tools.
    2. Compute the percentage of total debt represented by the current portion
       of long-term debt (rounded to one decimal place).
    3. Persist the result as a plain string with a trailing "%" sign.

Running example
---------------
$ python correct_plan.py --output answer.txt
"""

import argparse
from pathlib import Path

# Import the high-level tools exposed to the agent.
from tools import (
    get_current_portion_long_term_debt,
    get_total_debt,
    calculate_percentage,
)

FY_TARGET = 2006  # The question explicitly asks for fiscal 2006


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    # 1. Gather raw numbers (in millions)
    current_portion = get_current_portion_long_term_debt(FY_TARGET)
    total_debt = get_total_debt(FY_TARGET)

    # 2. Derive the required percentage
    pct_value = calculate_percentage(current_portion, total_debt, decimals=1)

    # 3. Format the final answer exactly as expected (e.g. "35.2%")
    answer_str = f"{pct_value}%"

    # 4. Persist
    output_path = Path(args.output)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
