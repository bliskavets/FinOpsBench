import argparse

from tools import get_amount_for_category


REPORT_DATE = "2007-12-31"
PART_CATEGORY = "due in one year or less"
TOTAL_CATEGORY = "total marketable securities"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage of securities due in one year or less to the total balance."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the numeric amounts (in millions) from the database via
    #    the provided data-access tool wrappers.
    # ------------------------------------------------------------------
    part_amount = get_amount_for_category(REPORT_DATE, PART_CATEGORY)
    total_amount = get_amount_for_category(REPORT_DATE, TOTAL_CATEGORY)

    # ------------------------------------------------------------------
    # 2. Compute the desired percentage and format it with one decimal
    #    place, followed by the percent symbol.
    # ------------------------------------------------------------------
    if total_amount == 0:
        raise ZeroDivisionError("Total amount cannot be zero when computing a percentage.")

    percent_value = (part_amount / total_amount) * 100  # raw percentage
    answer = f"{percent_value:.1f}%"  # one-decimal formatting, e.g., "21.8%"

    # ------------------------------------------------------------------
    # 3. Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
