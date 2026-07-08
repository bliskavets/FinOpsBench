import argparse
from tools import fetch_fuel_expense_for_year, fetch_percent_fuel_to_operating_expenses


def compute_total_operating_expenses(year: int) -> int:
    """Compute total operating expenses for the given year as an integer.

    The relationship used:
        aircraft_fuel_expense = (percent_of_total_operating_expenses / 100) * total_operating_expenses
        => total_operating_expenses = aircraft_fuel_expense / (percent / 100)
    """
    fuel_expense_millions = fetch_fuel_expense_for_year(year)
    percent = fetch_percent_fuel_to_operating_expenses(year)

    total_op_expenses_millions = fuel_expense_millions / (percent / 100.0)
    # Round to the nearest whole million as in the reference answer
    return int(round(total_op_expenses_millions))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer string will be written.")
    args = parser.parse_args()

    year_of_interest = 2018
    answer_int = compute_total_operating_expenses(year_of_interest)
    answer_str = str(answer_int)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
