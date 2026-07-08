#!/usr/bin/env python3
"""
correct_plan_augmented.py
=========================
Reference end-to-end implementation that solves the task *using exclusively*
the public toolset exposed in `tools_augmented.py`.

Logical chain followed (multi-hop):
    1. Retrieve every granular debt component for fiscal-year 2006 via
       `get_debt_components()`.
    2. Derive *total debt* indirectly by summing those components with
       `sum_amounts()` – we deliberately avoid the potential shortcut of
       querying the capital table directly so that the reasoning path remains
       demonstrably multi-step.
    3. Extract `current_portion_long_term_debt` from the same dictionary.
    4. Compute the requested percentage through `calculate_percentage()`.
    5. Persist the answer as a plain string, e.g. "35.2%".

The script can be invoked as follows:
    python correct_plan_augmented.py --output answer.txt
"""

import argparse
from pathlib import Path

# Import ONLY the public tools intended for agent use
from tools_augmented import (
    get_debt_components,
    sum_amounts,
    calculate_percentage,
)

FY_TARGET = 2006  # The question explicitly concerns fiscal 2006


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Destination file where the final answer string will be written.",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Gather all granular debt figures for the target fiscal year
    # ---------------------------------------------------------------------
    debt_items = get_debt_components(FY_TARGET)

    # Ensure the key we need is present (defensive programming)
    if "current_portion_long_term_debt" not in debt_items:
        raise KeyError(
            "Expected key 'current_portion_long_term_debt' not found in debt_items"
        )

    current_portion = debt_items["current_portion_long_term_debt"]

    # ---------------------------------------------------------------------
    # 2. Compute *total debt* indirectly by summing the components
    # ---------------------------------------------------------------------
    total_debt = sum_amounts(debt_items)

    # ---------------------------------------------------------------------
    # 3. Derive the desired percentage (rounded to one decimal place)
    # ---------------------------------------------------------------------
    pct_value = calculate_percentage(current_portion, total_debt, decimals=1)

    answer_str = f"{pct_value}%"  # e.g. "35.2%"

    # ---------------------------------------------------------------------
    # 4. Persist to the requested output path
    # ---------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
