import argparse


def main(output_path: str):
    """Compute the percentage of 2012 transaction revenues relative to total net revenues
    for the Investment Management segment and write it to the output file.
    """
    # Values extracted from the provided financial table (in millions)
    # Year 2012
    transaction_revenues_2012 = 416
    total_net_revenues_2012 = 5222

    # Calculate percentage
    percentage = round((transaction_revenues_2012 / total_net_revenues_2012) * 100)

    # Format as a percentage string
    answer = f"{percentage}%"

    # Write answer to file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for Investment Management percentage question.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)
