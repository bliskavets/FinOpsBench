import argparse

from tools import (
    get_utility_other_income,
    calculate_percentage_increase,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent increase in the utility's other income from 2005 to 2006"
    )
    parser.add_argument(
        "--output", required=True, help="Path of the file where the answer string will be written"
    )
    args = parser.parse_args()

    # Step 1: Fetch the numbers for the two years via the provided DB abstraction tools
    other_income_2005 = get_utility_other_income(2005)
    other_income_2006 = get_utility_other_income(2006)

    # Step 2: Calculate percentage increase using the helper tool
    percent_increase = calculate_percentage_increase(other_income_2005, other_income_2006)

    # Step 3: Format the result to the desired string representation (one decimal place + "%")
    answer = format_percentage(percent_increase, decimals=1)

    # Step 4: Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()