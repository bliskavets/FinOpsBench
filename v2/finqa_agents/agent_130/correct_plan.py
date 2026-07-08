import argparse

# Import the abstractions (tools) that sit on top of the SQLite database
from tools import (
    get_option_fair_value,
    calculate_growth_rate,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive growth rate of weighted-average fair value of options granted in 2009 using domain tools."  # noqa: E501
    )
    parser.add_argument(
        "--output", required=True, help="File path where the computed answer will be written"
    )
    args = parser.parse_args()

    # Step-1: Pull the fair-value figures for 2008 (previous year) and 2009 (current year)
    fair_value_2008 = get_option_fair_value(2008)
    fair_value_2009 = get_option_fair_value(2009)

    # Step-2: Compute the percentage growth rate from 2008 → 2009
    growth_rate_2009 = calculate_growth_rate(current_value=fair_value_2009, previous_value=fair_value_2008)

    # Step-3: Format the final answer exactly as expected (one decimal place plus % sign)
    answer = f"{growth_rate_2009}%"

    # Persist the answer for the evaluation harness
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()