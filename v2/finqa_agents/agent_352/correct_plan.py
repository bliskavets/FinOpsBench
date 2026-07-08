import argparse
from tools import (
    get_percentage_rental_amount_thousands,
    convert_thousands_to_dollars,
    sum_two_numbers,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer for the finance question using tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored."
    )
    args = parser.parse_args()

    # Step 1: Obtain the percentage-rental amounts for 2011 and 2010 (in thousands)
    rental_2011_thousands = get_percentage_rental_amount_thousands(2011)
    rental_2010_thousands = get_percentage_rental_amount_thousands(2010)

    # Step 2: Convert each amount from thousands to dollars
    rental_2011_dollars = convert_thousands_to_dollars(rental_2011_thousands)
    rental_2010_dollars = convert_thousands_to_dollars(rental_2010_thousands)

    # Step 3: Sum the two dollar amounts
    total_dollars = sum_two_numbers(rental_2011_dollars, rental_2010_dollars)

    # Step 4: Persist the final answer
    with open(args.output, "w") as f:
        f.write(str(total_dollars))


if __name__ == "__main__":
    main()
