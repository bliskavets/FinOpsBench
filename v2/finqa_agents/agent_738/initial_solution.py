import argparse


def calculate_percentage(long_term_debt: float, total_obligations: float) -> str:
    """Calculate percentage of long-term debt in the total contractual obligations.

    Returns percentage rounded to the nearest whole number followed by a % sign.
    """
    if total_obligations == 0:
        raise ValueError("Total obligations cannot be zero.")
    percentage = (long_term_debt / total_obligations) * 100
    # Round to the nearest whole number as is customary in financial statements
    rounded_percentage = round(percentage)
    return f"{rounded_percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Values extracted from the contractual obligations table (in millions)
    # | contractual obligations | total | long-term debt |
    long_term_debt = 3575.4  # $ in millions – long-term debt column "total"
    total_obligations = 4220.4  # $ in millions – overall total contractual obligations

    answer = calculate_percentage(long_term_debt, total_obligations)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()