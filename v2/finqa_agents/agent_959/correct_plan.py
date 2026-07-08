import argparse
from tools import (
    get_technical_solutions_operating_income,
    calculate_growth_rate,
    list_available_years_for_segment,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Discover which fiscal years are present for the Technical Solutions segment.
    years = list_available_years_for_segment("Technical Solutions")
    # We expect the two most-recent consecutive years to be the comparison period.
    if len(years) < 2:
        raise ValueError("Not enough data points to compute a growth rate.")

    # Sort to make sure they are in chronological order
    years.sort()
    previous_year, current_year = years[-2], years[-1]

    # 2. Fetch operating income for both years via the dedicated tool.
    previous_income = get_technical_solutions_operating_income(previous_year)
    current_income = get_technical_solutions_operating_income(current_year)

    # 3. Calculate the percentage growth using the helper tool.
    growth_rate_str = calculate_growth_rate(previous_income, current_income, precision=1)

    # 4. Persist the answer so the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(growth_rate_str)


if __name__ == "__main__":
    main()