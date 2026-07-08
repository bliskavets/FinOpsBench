import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data from the provided table for 2018
    aircraft_fuel_expense_millions = 9896  # in millions USD
    percent_of_total_operating_expenses = 23.6  # given as a percentage

    # Convert percentage to a decimal
    percent_decimal = percent_of_total_operating_expenses / 100.0

    # Total operating expenses can be derived since:
    # aircraft_fuel_expense = percent * total_operating_expenses
    total_operating_expenses_millions = aircraft_fuel_expense_millions / percent_decimal

    # The expected answer is an integer rounded value according to the example (41932)
    answer = str(int(round(total_operating_expenses_millions)))

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()