import argparse
from tools import get_collateral_payment_amount, calculate_difference


def main():
    parser = argparse.ArgumentParser(description="Derive the required collateral downgrade payment difference for 2013.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: fetch the individual downgrade payment requirements for 2013
    one_notch_payment = get_collateral_payment_amount(year=2013, notch_level="one")
    two_notch_payment = get_collateral_payment_amount(year=2013, notch_level="two")

    # Step 2: calculate the difference (two-notch minus one-notch)
    difference = calculate_difference(high_value=two_notch_payment, low_value=one_notch_payment)

    # Step 3: write the result as a string
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
