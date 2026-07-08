import argparse

from tools import (
    get_other_unrealized_comprehensive_income_balance,
    compute_difference,
)

"""correct_plan.py

Uses the public tools to compute the answer to the question:
    "What is the net change in the balance of the other unrealized comprehensive income in 2001?"

Computation steps (all via tools):
    1. Retrieve 2001 year-end balance.
    2. Retrieve 2000 year-end balance (the comparison base).
    3. Compute the arithmetic difference: 2001 minus 2000.

The result is then written to the path supplied via the --output argument.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: obtain balances for the two consecutive years
    balance_2001 = get_other_unrealized_comprehensive_income_balance(2001)
    balance_2000 = get_other_unrealized_comprehensive_income_balance(2000)

    # Step 2: compute the net change
    net_change = compute_difference(balance_2001, balance_2000)

    # Persist answer as plain string so that the evaluation harness can read it
    with open(args.output, "w") as f_out:
        f_out.write(str(net_change))


if __name__ == "__main__":
    main()
