import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Values extracted from the provided table (in millions of dollars)
    # Column "december 31 2017"
    credit_card_lines_2017 = 678_300  # credit card lines
    total_commitments_2017 = 985_174  # total

    # Calculate the percentage of credit card lines relative to total commitments
    percentage = (credit_card_lines_2017 / total_commitments_2017) * 100
    # Round to the nearest whole percentage as done in the official answer
    final_answer = f"{round(percentage)}%"

    # Write the result to the designated output file
    with open(args.output, "w") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
