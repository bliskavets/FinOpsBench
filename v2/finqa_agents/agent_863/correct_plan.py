import argparse

from tools import (
    get_future_minimum_rental_payment,
    calculate_decrease_amount,
    calculate_percentage_of_value,
)


def main(output_path: str):
    """Compute the percentual decrease in future minimum rental payments from 2008 to 2009."""

    # 1. Fetch raw data through the provided tools
    amount_2008 = get_future_minimum_rental_payment("2008")
    amount_2009 = get_future_minimum_rental_payment("2009")

    if amount_2008 is None or amount_2009 is None:
        raise ValueError("Required period data is missing in the database.")

    # 2. Compute the absolute decrease
    decrease_value = calculate_decrease_amount(amount_2008, amount_2009)

    # 3. Translate that absolute decrease into a percentage of the 2008 figure
    percent_decrease = calculate_percentage_of_value(decrease_value, amount_2008)

    # 4. Round and format the result as a percentage string
    answer = f"{round(percent_decrease, 2)}%"

    # 5. Persist answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)