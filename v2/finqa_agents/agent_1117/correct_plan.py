import argparse
from tools import (
    get_note_rate_percent,
    get_note_principal_million,
    calculate_annual_interest_expense,
)


NOTE_NAME = "7.125% notes"
YEAR = 2005


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer should be written"
    )
    args = parser.parse_args()

    # Step-1: fetch required raw data through tools
    rate_percent = get_note_rate_percent(NOTE_NAME, YEAR)
    principal_million = get_note_principal_million(NOTE_NAME, YEAR)

    # Step-2: compute the annual interest expense (in millions)
    interest_expense_million = calculate_annual_interest_expense(
        principal_million, rate_percent
    )

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        # Convert to str to comply with expected interface
        f.write(str(interest_expense_million))


if __name__ == "__main__":
    main()
