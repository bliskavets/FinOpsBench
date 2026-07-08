import argparse

# Import augmented toolset
from tools_augmented import (
    get_transaction_type_id,
    get_transaction_units_by_id,
    calculate_percentage,
)


def main():
    """Compute the percentage of restricted stock cancelled in 2013
       using the *augmented* tool chain (>=5 tool invocations)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    target_year = 2013

    # ------------------------------------------------------------------
    # Hop 1 & 2: resolve human-readable transaction names to their IDs
    # ------------------------------------------------------------------
    balance_begin_id = get_transaction_type_id("balance_begin")  # hop-1
    cancelled_id     = get_transaction_type_id("cancelled")      # hop-2

    # ------------------------------------------------------------------
    # Hop 3 & 4: fetch the numeric units for each (year, tx_type_id) pair
    # ------------------------------------------------------------------
    beginning_balance_units = get_transaction_units_by_id(target_year, balance_begin_id)  # hop-3
    cancelled_units         = get_transaction_units_by_id(target_year, cancelled_id)      # hop-4

    # ------------------------------------------------------------------
    # Hop 5: translate the raw figures into a human-readable percentage
    # ------------------------------------------------------------------
    answer = calculate_percentage(cancelled_units, beginning_balance_units, precision=2)  # hop-5

    # Persist the answer for the evaluator
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
