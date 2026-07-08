import argparse

from tools import (
    get_allowance_amount,
    calculate_percentage,
)

# -----------------------------------------------------------------------------
# correct_plan.py – uses the high-level tools to obtain the requested figure
# -----------------------------------------------------------------------------
# Question to answer:
#   "What was 2018 allowance for borrowed funds used during construction as a
#    percentage of allowance for other funds used during construction?"
#
# Strategy (1-hop data fetch + 1 calculation):
#   1. Pull 2018 "borrowed" allowance amount via the provided DB abstraction.
#   2. Pull 2018 "other"   allowance amount the same way.
#   3. Feed the two numbers into `calculate_percentage` (1 decimal place).
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute 2018 borrowed-to-other AFUDC allowance percentage.")
    parser.add_argument("--output", required=True, help="Path to output file.")
    args = parser.parse_args()

    borrowed_2018 = get_allowance_amount(2018, "borrowed")
    other_2018 = get_allowance_amount(2018, "other")

    answer = calculate_percentage(borrowed_2018, other_2018, decimals=1)

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
