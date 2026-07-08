import argparse


def compute_interest_portion():
    """Compute the portion (in %) of the future minimum lease payments that will be used for interest payments.

    The calculation follows the information given in the problem statement table:
        - Total future minimum lease payments (in thousands)  = 321,237
        - Amount representing interest (in thousands)         = 73,512

    The required answer is the interest amount divided by the total payments, expressed as a percentage
    rounded to one decimal place.
    """
    total_future_minimum_lease_payments_thousands = 321_237
    interest_component_thousands = 73_512

    # Compute the percentage
    percentage = (interest_component_thousands / total_future_minimum_lease_payments_thousands) * 100
    # round to one decimal place as shown in the correct answer (22.9%)
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the portion of future minimum lease payments that will be used for interest payments.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_interest_portion()

    # Write the answer into the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
