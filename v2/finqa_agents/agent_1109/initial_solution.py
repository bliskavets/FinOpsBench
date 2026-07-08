import argparse, math

def compute_percentage(value_numerator: int, value_denominator: int) -> str:
    """
    Computes the percentage of two integers and rounds **up** to two decimal
    places in order to replicate the presentation approach that is frequently
    used in financial statements (i.e., always show at least the minimal
    movement when decimals are truncated).
    """
    raw_percentage = (value_numerator / value_denominator) * 100
    # Round **up** to two decimals (ceiling on the second decimal place)
    shifted = raw_percentage * 100  # shift two decimal digits to the left
    ceiled = math.ceil(shifted)     # ceiling
    rounded_up_percentage = ceiled / 100
    return f"{rounded_up_percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage and store it in the output file.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    # Values for the year 2008 taken from the provided financial statement table
    # All numbers are in millions.
    #   • Loans held-for-sale (absolute value)  =  2,728
    #   • Total loans (absolute value)         =  3,897
    # The question asks for:  loans-held-for-sale  /  total-loans
    loans_held_for_sale_2008 = 2728
    total_loans_2008 = 3897

    answer = compute_percentage(loans_held_for_sale_2008, total_loans_2008)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
