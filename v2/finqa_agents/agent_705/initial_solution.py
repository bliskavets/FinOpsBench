import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute decrease in fair value of ARS investments between 2009 and 2008 from the given scenario.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Values extracted from the provided table in the scenario description.
    fair_value_dec_31_2008 = 192  # in millions
    fair_value_dec_31_2009 = 180  # in millions

    # Calculate the decrease (positive number for a drop in value)
    decrease = fair_value_dec_31_2008 - fair_value_dec_31_2009

    # Prepare the answer as a string, matching the expected format.
    answer = str(decrease)

    # Write the answer to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
