#!/usr/bin/env python3
"""correct_plan_augmented.py – Step 7 (fixed)
================================================
Reference implementation that solves – using ONLY the public helpers from
`tools_augmented.py` – the benchmark question:
    How many total stock options were granted in 2014 and 2015 combined?

This version fixes a SyntaxError caused by an unterminated string literal in
`locate_stock_option_program_id()`.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools_augmented import (
    get_company_id_by_name,
    list_programs_for_company,
    get_grants_awarded,
    add_numbers,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
COMPANY_NAME = "ExampleCorp PLC"  # focal company named in the disclosure
TARGET_YEARS = [2014, 2015]
TARGET_PROGRAM_KEYWORD = "employee stock option"  # recognisable substring


# ---------------------------------------------------------------------------
# Helper logic (only uses public tools)
# ---------------------------------------------------------------------------

def locate_stock_option_program_id(company_id: int) -> int:
    """Return the *program_id* for ExampleCorp's primary employee stock-option plan.

    The augmented dataset may contain several stock-option programmes
    (different divisions, subsidiaries, etc.).  We follow a simple heuristic:
    choose the programme whose name contains the phrase defined by
    `TARGET_PROGRAM_KEYWORD` (case-insensitive).  This matches the intended
    Employee Stock Option Plan (programme_id 100 in the seeded data).
    """

    programmes = list_programs_for_company(company_id, award_type="stock_options")

    for prog_id, prog_name, _division_id in programmes:
        if TARGET_PROGRAM_KEYWORD in prog_name.lower():
            return prog_id

    # If not found raise an explanatory error so test harness surfaces it.
    raise KeyError(
        f"Could not locate a stock-option programme containing the keyword '{TARGET_PROGRAM_KEYWORD}' for company_id {company_id}."
    )


def compute_total_options_2014_2015() -> int:
    """Execute the full multi-hop reasoning chain using only tool calls."""

    # 1. Focal company → id
    company_id = get_company_id_by_name(COMPANY_NAME)

    # 2. Locate the specific employee stock-option plan
    program_id = locate_stock_option_program_id(company_id)

    # 3. Retrieve grants for each target year
    grants_2014 = get_grants_awarded(program_id, 2014)
    grants_2015 = get_grants_awarded(program_id, 2015)

    # 4. Sum using the arithmetic helper (two-hop aggregation)
    total = add_numbers(grants_2014, grants_2015)

    return total


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args(argv)

    answer_int = compute_total_options_2014_2015()
    Path(args.output).write_text(str(answer_int))


if __name__ == "__main__":
    main(sys.argv[1:])
