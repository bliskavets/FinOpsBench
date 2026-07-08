#!/usr/bin/env python
"""correct_plan.py
------------------
Deterministic (non-agent) reference implementation that solves the task

    "In 2008, what was the percentage change in the unrecognized tax benefits?"

exclusively by using the public tools exposed in tools.py.  The program is
meant to serve as ground-truth logic that an LLM agent should be able to
re-discover by orchestrating the same tools.
"""

import argparse

# Import ONLY the public API from tools.py
from tools import (
    list_unrecognized_tax_benefit_points,
    get_unrecognized_tax_benefit_amount,
    calculate_percentage_change,
)


def solve_for_percentage_change(fiscal_year: int = 2008) -> str:
    """Return the percentage change for a given fiscal year as a string with %."""
    # 1) Discover which point-in-year labels exist for the requested fiscal year.
    points = list_unrecognized_tax_benefit_points(fiscal_year)
    if "beginning" not in points or "ending" not in points:
        raise RuntimeError(
            f"Required data points missing for fiscal year {fiscal_year}: {points}"
        )

    # 2) Retrieve the numeric amounts (in thousands) for the start and end of the year.
    start_amount = get_unrecognized_tax_benefit_amount(fiscal_year, "beginning")
    end_amount = get_unrecognized_tax_benefit_amount(fiscal_year, "ending")

    # 3) Compute percentage change and format the answer.
    pct_change = calculate_percentage_change(start_amount, end_amount, decimals=1)
    return f"{pct_change}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage change in unrecognized tax benefits for 2008 using tools."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = solve_for_percentage_change(2008)

    # Persist the answer so the evaluation framework can read it later.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
