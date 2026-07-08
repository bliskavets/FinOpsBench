import argparse
import os
from tools import (
    get_available_expense_years,
    get_expense_amount,
    calculate_percentage_increase,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: Discover which years have records for contingent rent expense
    years = get_available_expense_years("contingent_rent")
    # We expect 2010 and 2011 to be present; let us locate them explicitly.
    if 2010 not in years or 2011 not in years:
        raise ValueError("Required years 2010 and 2011 not found in database records.")

    # Step 2: Retrieve the actual amounts for each year (in millions)
    amt_2010 = get_expense_amount("contingent_rent", 2010)
    amt_2011 = get_expense_amount("contingent_rent", 2011)

    # Step 3: Compute the percentage increase from 2010 to 2011
    percent_change = calculate_percentage_increase(amt_2010, amt_2011)

    # Step 4: Persist the result to the designated output path
    os.makedirs(os.path.dirname(args.output), exist_ok=True) if os.path.dirname(args.output) else None
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percent_change)


if __name__ == "__main__":
    main()