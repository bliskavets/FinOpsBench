import argparse
from tools import get_collateral_or_termination_payment


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Year we are interested in per the question
    target_year = 2012

    # Use the provided abstraction tools to retrieve the needed figures
    one_notch_payment = get_collateral_or_termination_payment(target_year, 1)
    two_notch_payment = get_collateral_or_termination_payment(target_year, 2)

    # Compute the difference requested in the question
    difference = two_notch_payment - one_notch_payment

    # Persist the answer as plain text
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()