import argparse

from tools_augmented import (
    resolve_year_id,
    get_fuel_expense,
    get_category_percentage,
    compute_total_operating_expenses,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # 1) Translate the plain year 2013 to the opaque internal year_id string
    year_id = resolve_year_id(2013)

    # 2) Gather the two key financial figures for that year
    fuel_expense = get_fuel_expense(year_id)          # in millions USD
    fuel_pct = get_category_percentage(year_id, "Fuel")  # as percentage of total

    # 3) Derive total mainline operating expenses
    total_expenses = compute_total_operating_expenses(fuel_expense, fuel_pct)

    # 4) Persist answer
    with open(args.output, "w") as f:
        f.write(str(total_expenses))

if __name__ == "__main__":
    main()
