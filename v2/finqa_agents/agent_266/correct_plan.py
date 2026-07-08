import argparse
from tools import (
    get_aircraft_fuel_expense,
    get_fuel_share_of_total,
    calculate_total_operating_expenses,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step-1: retrieve basic figures for 2013
    fuel_expense_2013 = get_aircraft_fuel_expense("2013")
    pct_share_2013 = get_fuel_share_of_total("2013")

    # Step-2: derive total operating expenses using the helper provided
    total_ops_expenses_2013 = calculate_total_operating_expenses(
        fuel_expense_2013, pct_share_2013
    )

    # Step-3: persist the answer (as a string, integer millions)
    with open(args.output, "w") as f:
        f.write(str(total_ops_expenses_2013))


if __name__ == "__main__":
    main()