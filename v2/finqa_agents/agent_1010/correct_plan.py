import argparse
from tools import (
    list_available_expense_years,
    get_rental_expense,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser(description="Correct plan that uses tools to answer the rental-expense question.")
    parser.add_argument("--output", required=True, help="Where to write the answer string.")
    args = parser.parse_args()

    # 1. Discover which fiscal years are available in the DB
    years = list_available_expense_years()

    # 2. Ensure the specific years we need are present
    if 2008 not in years or 2009 not in years:
        raise ValueError("Required years 2008 and/or 2009 are missing from the database.")

    # 3. Fetch rental expenses for the two years (in millions USD)
    expense_2008 = get_rental_expense(2008)
    expense_2009 = get_rental_expense(2009)

    # 4. Compute the percentage change from 2008 -> 2009
    pct_change = calculate_percentage_change(expense_2008, expense_2009)

    # 5. Round to nearest whole percent as per expected answer formatting
    answer_str = f"{round(pct_change):d}%"

    # 6. Write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()