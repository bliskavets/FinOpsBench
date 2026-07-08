#!/usr/bin/env python3
"""
correct_plan_augmented.py

Deterministic oracle that solves the task *using only the functions exposed in
`tools_augmented.py`* – i.e. the same tool set that a learning agent will have
access to in the augmented environment.

Target question (for reference):
    "what is the fluctuation of the credit spread in 2008 and 2009 , in basis
    points?"

Reasoning chain implemented here (must mirror what an ideal agent should do):
    1. Retrieve *all* credit-spread sensitivity snapshots for the calendar
       year 2008 (tool: `list_credit_spread_snapshots_for_year`).
    2. Retain only the end-of-year, parallel-shift entry (tool:
       `filter_parallel_eoy_snapshots`).
    3. Extract the single numeric value from the filtered list (tool:
       `extract_single_sensitivity`). -> sensitivity_2008
    4. Repeat steps 1-3 for calendar year 2009. -> sensitivity_2009
    5. Compute the percentage change from 2008 to 2009 (tool:
       `calculate_percentage_change`).  The annual-report wording equates this
       percentage to a movement expressed in basis points; the required
       formatting is one decimal place. -> fluctuation_bp

The script writes the answer to the path supplied via `--output` (or prints to
stdout when the argument is omitted).
"""

import argparse
from pathlib import Path

from tools_augmented import (
    list_credit_spread_snapshots_for_year,
    filter_parallel_eoy_snapshots,
    extract_single_sensitivity,
    calculate_percentage_change,
)

def _get_eoy_parallel_sensitivity(year: int) -> float:
    """Helper that returns the end-of-year, tenor-0 sensitivity for `year`."""
    snapshots = list_credit_spread_snapshots_for_year(year)
    eoy_parallel = filter_parallel_eoy_snapshots(snapshots)
    return extract_single_sensitivity(eoy_parallel)

def derive_credit_spread_fluctuation() -> str:
    """Carry out full reasoning chain and return fluctuation as str."""
    sens_2008 = _get_eoy_parallel_sensitivity(2008)
    sens_2009 = _get_eoy_parallel_sensitivity(2009)

    fluctuation = calculate_percentage_change(sens_2008, sens_2009)
    return f"{fluctuation:.1f}"

def main():
    parser = argparse.ArgumentParser(description="Compute credit-spread fluctuation using augmented tools")
    parser.add_argument("--output", type=Path, default=None, help="File to write answer (stdout if omitted)")
    args = parser.parse_args()

    answer = derive_credit_spread_fluctuation()

    if args.output is None:
        print(answer)
    else:
        args.output.write_text(answer)

if __name__ == "__main__":
    main()
