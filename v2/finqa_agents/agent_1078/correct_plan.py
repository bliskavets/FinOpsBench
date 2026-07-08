import argparse

from tools import get_commercial_paper_amount, calculate_percentage


def main():
    """Derive the percentage of commercial paper attributable to bank subsidiaries.

    Steps:
        1. Pull the outstanding commercial-paper amount for bank subsidiaries on 2010-12-31.
        2. Pull the total Citigroup outstanding commercial-paper amount for the same date.
        3. Compute the percentage (rounded to the nearest whole number).
        4. Persist the answer to the --output file.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written.")
    args = parser.parse_args()

    REPORT_DATE = "2010-12-31"

    # 1. Fetch data via the provided abstraction tools
    bank_cp = get_commercial_paper_amount(REPORT_DATE, "bank")
    total_cp = get_commercial_paper_amount(REPORT_DATE, "total_citigroup")

    # 2. Calculate percentage
    answer = calculate_percentage(bank_cp, total_cp, rounded=True)  # expected "61%"

    # 3. Output result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
