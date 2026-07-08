import argparse

from tools import (
    get_unrecognized_tax_benefit_balance,
    get_projected_reduction_range,
)


def compute_new_balance() -> int:
    """Compute the new balance if the maximum projected reduction occurs."""
    # 1. Retrieve the June-30-2011 balance
    balance_2011 = get_unrecognized_tax_benefit_balance("2011-06-30")

    # 2. Obtain the projected reduction range and pick the maximum value
    low, high = get_projected_reduction_range()
    projected_max_reduction = max(low, high)

    # 3. Apply the reduction
    return balance_2011 - projected_max_reduction


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_new_balance()

    # Write the answer as a plain string
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
