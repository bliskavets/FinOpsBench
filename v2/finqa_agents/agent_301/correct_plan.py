import argparse
from tools import (
    list_available_loan_report_years,
    get_loans_reported_amount,
    calculate_percentage_change,
)


def main(output_path: str):
    # 1. Discover which years are available in the database
    years = list_available_loan_report_years()

    # The task explicitly asks for the change from 2012 to 2013.
    # We make sure both years are present.
    if 2012 not in years or 2013 not in years:
        raise ValueError("Required years (2012, 2013) are not present in the database.")

    # 2. Fetch the loans‐reported amounts (in millions) for each year
    loans_2012 = get_loans_reported_amount(2012)
    loans_2013 = get_loans_reported_amount(2013)

    # 3. Calculate the percentage change – round to the nearest whole number
    percent_change_str = calculate_percentage_change(loans_2012, loans_2013, rounding="nearest")

    # 4. Persist the result
    with open(output_path, "w") as f:
        f.write(percent_change_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percentage change in JPMorgan reported loans from 2012 to 2013.")
    parser.add_argument("--output", required=True, help="File path where the answer string should be written")
    args = parser.parse_args()
    main(args.output)
