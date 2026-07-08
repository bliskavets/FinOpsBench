import argparse

from tools_augmented import (
    get_beginning_balance,
    get_ending_balance,
    compute_net_movement,
)

"""correct_plan_augmented.py
This script contains the *ground-truth* solution path that an eventual agent
should be able to discover by orchestrating the available tools.

Strategy
--------
1. Fetch the beginning balance of unrecognised tax benefits for 2007.
2. Fetch the ending balance of the same year.
3. Compute the difference (ending – beginning).  This is the *actual change*
   asked for in the question.
4. (Optional internal cross-check)  Calculate the net movement using the
   reconciliation line-items and assert it matches the difference obtained in
   step 3.  This demonstrates that multiple reasoning paths converge to the
   same result and guarantees internal consistency of the dataset.

The final answer is written as a plain string (integer if no fractional part)
into the file supplied via the --output argument.
"""


def compute_actual_change_2007() -> float:
    """Return the actual net change in 2007 unrecognised tax benefits (millions)."""
    beginning = get_beginning_balance(2007)
    ending = get_ending_balance(2007)
    change = ending - beginning

    # Internal consistency check using an alternative tool chain
    net_movement = compute_net_movement(2007)
    assert abs(net_movement - change) < 1e-6, (
        "Data inconsistency: difference between balances does not match "
        "sum of movements."
    )
    return change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    change_value = compute_actual_change_2007()

    # Format: omit trailing .0 if the number is an integer
    answer_str = str(int(change_value)) if change_value.is_integer() else str(change_value)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
