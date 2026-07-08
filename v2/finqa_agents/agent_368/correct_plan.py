import argparse

from tools import (
    identify_latest_year,
    identify_previous_year,
    get_foreign_cash_amount,
    calculate_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the increase in cash, cash equivalents and marketable securities held by foreign subsidiaries between the two most recent fiscal years available."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer should be written"
    )
    args = parser.parse_args()

    # Step 1: determine the most recent fiscal year in the database
    latest_year = identify_latest_year()

    # Step 2: determine the fiscal year immediately preceding the latest year
    previous_year = identify_previous_year(latest_year)

    # Step 3: retrieve the amounts (in billions USD) for both years
    latest_amount = get_foreign_cash_amount(latest_year)
    previous_amount = get_foreign_cash_amount(previous_year)

    # Step 4: calculate the increase (positive value) or decrease (negative value)
    difference = calculate_difference(latest_amount, previous_amount)

    # Step 5: write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()