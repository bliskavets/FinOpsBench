import argparse

from tools_augmented import get_amount, calculate_percentage

# ---------------------------------------------------------------------------
# Constants that define the *specific* information required by the question.
# ---------------------------------------------------------------------------
COMPANY_NAME = "3M"  # the filing entity referenced in the scenario
REPORT_DATE = "2007-12-31"  # year-end date from the disclosure
PART_BUCKET = "due in one year or less"  # maturity bucket of interest
TOTAL_BUCKET = "total marketable securities"  # denominator category


def derive_percentage() -> str:
    """Retrieve the two relevant balances from the DB and compute the percent."""
    # Hop 1 – fetch the *part* amount (securities due ≤ 1 year)
    part_amount = get_amount(COMPANY_NAME, REPORT_DATE, PART_BUCKET)

    # Hop 2 – fetch the *whole* amount (total marketable securities)
    total_amount = get_amount(COMPANY_NAME, REPORT_DATE, TOTAL_BUCKET)

    # Hop 3 – perform the arithmetic & formatting
    return calculate_percentage(part_amount, total_amount, decimals=1)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage that securities due in one year or less "
            "represent of the total marketable securities balance, using the "
            "augmented tool set and database."
        )
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = derive_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
