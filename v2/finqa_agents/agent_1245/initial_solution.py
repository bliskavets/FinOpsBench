import argparse
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Manually transcribed numeric values from the scenario's contractual obligations table.
    # The table provides the breakdown of the company contractual obligations in total
    # and by the timing buckets.  We only need the grand-total line to answer the question
    # "what percent of contractual obligations are due in less than 1 year?"
    contractual_obligations_row = {
        "total": 218.6,          # Total contractual obligations (USD millions)
        "less_than_1_year": 190.0  # Amount due in less than 1 year (USD millions)
    }

    # Compute the percentage
    percentage = (contractual_obligations_row["less_than_1_year"] / contractual_obligations_row["total"]) * 100

    # Format to two decimal places as shown in the expected answer
    answer = f"{percentage:.2f}%"

    # Write answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()