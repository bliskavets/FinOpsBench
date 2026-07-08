import argparse


def compute_percentage():
    """Compute the percentage of income taxes recovered through rates that composed total regulatory liabilities in 2017.

    The values are sourced from the provided table in the scenario description:
        - income taxes recovered through rates (2017): $1,242 million
        - total regulatory liabilities (2017): $1,664 million
    """
    income_taxes_2017 = 1242  # in millions of dollars
    total_liabilities_2017 = 1664  # in millions of dollars

    percentage = (income_taxes_2017 / total_liabilities_2017) * 100
    # We follow the financial statement convention of showing whole-number percentages.
    # The annual report rounds to the nearest whole percent, so we replicate that here.
    rounded_percentage = round(percentage)
    return f"{rounded_percentage}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required financial percentage and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
