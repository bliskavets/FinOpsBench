import argparse
from tools import get_statutory_surplus_amount, calculate_growth_rate


def main(output_path: str):
    # 1. Retrieve the statutory surplus amounts for the property & casualty subsidiaries
    surplus_2012 = get_statutory_surplus_amount("property_and_casualty", 2012)
    surplus_2011 = get_statutory_surplus_amount("property_and_casualty", 2011)

    # 2. Compute the growth rate (percentage form)
    growth_rate = calculate_growth_rate(surplus_2012, surplus_2011, as_percentage=True)

    # 3. Round to one decimal place as presented in the reference answer
    answer = f"{round(growth_rate, 1)}%"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    main(args.output)