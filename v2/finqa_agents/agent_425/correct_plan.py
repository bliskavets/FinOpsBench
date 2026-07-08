import argparse

from tools import list_years_with_pretax_pension_expense, get_pretax_pension_expense


def main(output_path: str):
    """Derive the year-over-year decrease in pretax pension expense from 2009 to
    2010 using the public helper tools.  The logic deliberately uses the helper
    that lists available years to demonstrate a multi-hop workflow (discover
    relevant years ➜ fetch individual amounts ➜ compute delta).
    """

    # 1. Discover which fiscal years are present in the database
    available_years = list_years_with_pretax_pension_expense()

    # 2. Ensure both target years are available
    required_years = {2009, 2010}
    if not required_years.issubset(set(available_years)):
        missing = required_years.difference(available_years)
        raise ValueError(f"Missing pretax pension expense data for: {sorted(missing)}")

    # 3. Retrieve the pretax pension expense (in millions) for each year
    expense_2009 = get_pretax_pension_expense(2009)
    expense_2010 = get_pretax_pension_expense(2010)

    # 4. Compute the decrease (positive number because 2009 > 2010)
    decrease = expense_2009 - expense_2010

    # 5. Persist the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the YoY decrease in pretax pension expense from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)