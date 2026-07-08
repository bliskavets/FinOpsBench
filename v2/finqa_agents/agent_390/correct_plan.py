import argparse

# Import the high-level domain tools
from tools import (
    get_beginning_balance,
    get_cancelled_units,
    calculate_percentage,
)

def main():
    """Derive the percentage of restricted stock cancelled in 2013.

    The logic purposefully chains together multiple tool calls so that an
    agent (or evaluator) must perform several hops:
        1. Fetch the beginning balance for 2013.
        2. Fetch the cancelled units for 2013.
        3. Compute the percentage via the dedicated helper.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer will be written",
    )
    args = parser.parse_args()

    target_year = 2013

    # Step 1: retrieve the beginning balance for 2013
    beginning_balance = get_beginning_balance(target_year)

    # Step 2: retrieve how many units were cancelled in 2013
    cancelled_units = get_cancelled_units(target_year)

    # Step 3: compute the percentage (formatted as 'xx.xx%')
    answer = calculate_percentage(cancelled_units, beginning_balance, precision=2)

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
