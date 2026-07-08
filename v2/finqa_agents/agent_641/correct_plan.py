import argparse

from tools import (
    get_purchase_obligation_amount,
    get_helium_purchase_obligation_amount,
)

"""
correct_plan.py
---------------
This script demonstrates the *reference* reasoning chain that should be
replicated by an agent using the provided tools.  It purposely limits
itself to those abstractions – it never queries the database directly.
Steps:
1.   Retrieve the total unconditional purchase-obligation amount (all
     years combined) via `get_purchase_obligation_amount('total')`.
2.   Retrieve the portion that relates specifically to helium via
     `get_helium_purchase_obligation_amount()`.
3.   Compute the percentage and format with two decimals.
The final answer is written to the path passed through ``--output``.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File in which to store the final answer")
    args = parser.parse_args()

    # --- 1. Obtain the figures ------------------------------------------------
    total_obligations = get_purchase_obligation_amount("total")
    helium_obligations = get_helium_purchase_obligation_amount()

    # --- 2. Compute the percentage -------------------------------------------
    percentage = helium_obligations / total_obligations * 100
    answer = f"{percentage:.2f}%"  # two-decimal format as required

    # --- 3. Persist -----------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()