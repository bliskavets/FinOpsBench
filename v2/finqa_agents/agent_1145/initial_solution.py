import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Values extracted from the disclosure table for the year 2006 (amounts in thousands)
    total_outstanding_2006 = 3_543_016  # "total" row, 2006 column
    current_portion_2006 = 253_907      # "less current portion of other long-term obligations" row, 2006 column

    # Compute the percentage of the total that is classified as current
    percentage_current = current_portion_2006 / total_outstanding_2006 * 100

    # The disclosure answer is generally stated as a whole-number percentage
    answer_str = f"{round(percentage_current):d}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
