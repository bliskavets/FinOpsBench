#!/usr/bin/env python3
"""
correct_plan.py

Determines the answer to the question

    "what are the total current liabilities for 2013?"

by using the official tool-layer helpers defined in *tools.py* that sit on top
of the synthetic SQLite finance database created earlier.

Operational definition (from scenario & prior reasoning):
    current liabilities = short-term borrowings
                        + current portion of long-term debt

The question expects that amount expressed as a percentage of the company’s
long-term debt, rounded to one decimal – the convention used in the financial
statement.  The final answer is therefore a string such as "47.1%".

The script must be stand-alone and deterministic.  It may **only** rely on the
publicly declared tools (no direct SQL).  The resulting string is written to
the file supplied via `--output`.
"""

import argparse
from pathlib import Path

# Import the officially exposed tools
from tools import (
    get_current_liabilities,
    get_long_term_debt,
    calculate_percentage,
)


def compute_answer() -> str:
    """Encapsulate the multi-hop reasoning that leads to the final answer."""
    fiscal_year = 2013

    # 1. Obtain the total current liabilities (in millions) for 2013
    current_liabilities = get_current_liabilities(fiscal_year)

    # 2. Obtain the long-term debt (in millions) for 2013 – denominator
    long_term_debt = get_long_term_debt(fiscal_year)

    # 3. Express the ratio as a percentage with one decimal place
    answer = calculate_percentage(current_liabilities, long_term_debt, decimals=1)
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path, help="Where to write the final answer")
    args = parser.parse_args()

    answer = compute_answer()
    args.output.write_text(answer)


if __name__ == "__main__":
    main()
