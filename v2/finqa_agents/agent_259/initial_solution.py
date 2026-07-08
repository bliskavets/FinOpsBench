import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    # Values extracted from the table in the scenario description.
    # Effective price per share for the two dates (in USD)
    price_dec_2011 = 101.75  # December 2011
    price_jul_2012 = 125.50  # July 2012

    # Calculate percentage change
    percentage_change = (price_jul_2012 - price_dec_2011) / price_dec_2011 * 100

    # Round to one decimal place as shown in the correct answer
    percentage_change_rounded = round(percentage_change, 1)

    answer = f"{percentage_change_rounded}%"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()