"""
correct_plan.py
----------------
Deterministic implementation of the reasoning chain that an agent is
supposed to discover by composing the available tools.

Goal: Answer the question –
    "What was the change in unrecognized tax benefits between 2007 and 2008?"

Available tools (imported from tools.py):
    1. get_unrecognized_tax_balance(year) -> int
    2. calculate_absolute_difference(amount1, amount2) -> int

The logic is straightforward but intentionally broken into multiple calls
mirroring the multi-hop reasoning path we want agents to follow:
    • fetch 2007 ending balance
    • fetch 2008 ending balance
    • compute absolute difference between the two balances

The computed integer is then written to the file provided via --output.
"""

import argparse
from tools import (
    get_unrecognized_tax_balance,
    calculate_absolute_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in unrecognized tax benefits between 2007 and 2008."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file that will contain the final answer as plain text.",
    )
    args = parser.parse_args()

    # --- Step 1: Retrieve balances for both years via the provided DB abstraction tools ---
    balance_2007 = get_unrecognized_tax_balance(2007)
    balance_2008 = get_unrecognized_tax_balance(2008)

    # --- Step 2: Compute the absolute difference (i.e., the change) ---
    change_value = calculate_absolute_difference(balance_2008, balance_2007)

    # --- Step 3: Persist the result ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_value))


if __name__ == "__main__":
    main()
