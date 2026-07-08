import argparse

from tools import (
    fetch_noncontrolling_net_income,
    compute_difference,
    compute_percentage_increase,
)


def main():
    parser = argparse.ArgumentParser(
        description="Execute the reference plan that solves the question using the available tools.")
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the computed answer will be written.",
    )
    args = parser.parse_args()

    # 1. Retrieve the required figures for both fiscal years
    income_2009 = fetch_noncontrolling_net_income(2009)
    income_2008 = fetch_noncontrolling_net_income(2008)

    # 2. Compute the absolute change between the two years
    difference = compute_difference(income_2009, income_2008)

    # 3. Translate the absolute change into a percentage increase over the 2008 base
    percent_increase = compute_percentage_increase(difference, income_2008)

    # 4. Format the answer to one decimal place followed by the percent symbol
    answer = f"{percent_increase:.1f}%"

    # 5. Persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()