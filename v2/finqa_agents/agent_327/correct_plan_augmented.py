#!/usr/bin/env python
"""correct_plan_augmented.py
--------------------------------
Ground-truth (non-agent) reference implementation that answers the question:

    "In 2008 what was the percentage change in the unrecognized tax benefits?"

using ONLY the public tools exposed by tools_augmented.py.  This mirrors the
multi-hop reasoning path an LLM agent is expected to discover:

1. Retrieve the opening balance for fiscal year 2008.
2. Determine the ending balance by adding the net change for that year
   (or use the convenience helper that does this internally).
3. Calculate the percentage change and format it with one decimal place.
"""

import argparse

# Import ONLY public APIs from tools_augmented.py
from tools_augmented import (
    get_opening_unrecognized_tax_benefit_balance,
    compute_ending_unrecognized_tax_benefit_balance,
    calculate_percentage_change,
)


def solve_percentage_change_2008() -> str:
    """Return the 2008 percentage change as a human-readable string (e.g. "56.6%")."""
    fiscal_year = 2008

    # Step 1 – opening balance (Jan-01-2008) in thousands
    opening_k = get_opening_unrecognized_tax_benefit_balance(fiscal_year)

    # Step 2 – ending balance (Dec-31-2008) computed from opening + Σ(events)
    ending_k = compute_ending_unrecognized_tax_benefit_balance(fiscal_year)

    # Step 3 – percentage change rounded to one decimal place
    pct = calculate_percentage_change(opening_k, ending_k, decimals=1)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute 2008 percentage change in unrecognized tax benefits using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = solve_percentage_change_2008()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
