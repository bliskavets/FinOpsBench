#!/usr/bin/env python3
"""
correct_plan.py

Uses the high-level tools exposed in tools.py to answer the finance
question:
    «What was the percentage change in the allowance for uncollectible
     accounts from year-end 2003 to 2004?»

The solution purposefully goes through the two-hop reasoning path the
agent is expected to discover:
    1. Retrieve 2003 year-end allowance via `fetch_allowance_eoy`.
    2. Retrieve 2004 year-end allowance via `fetch_allowance_eoy`.
    3. Feed both numbers into `compute_percentage_change` to obtain the
       signed percentage string (rounded as per business logic).

The answer is then written to the file supplied through --output.
"""
import argparse
from pathlib import Path

from tools import fetch_allowance_eoy, compute_percentage_change

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in the allowance for "
            "uncollectible accounts from year-end 2003 to 2004 using the "
            "pre-defined tools."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Step 1 & 2: gather the required raw data
    allowance_2003 = fetch_allowance_eoy(2003)
    allowance_2004 = fetch_allowance_eoy(2004)

    # Step 3: compute the requested metric
    answer = compute_percentage_change(allowance_2003, allowance_2004)

    # Persist the result so the evaluation harness can pick it up
    Path(args.output).write_text(answer)

if __name__ == "__main__":
    main()
