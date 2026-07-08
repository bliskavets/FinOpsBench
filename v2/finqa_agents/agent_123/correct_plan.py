import argparse

from tools import (
    list_years_with_metric,
    get_financial_metric_value,
    calculate_percentage_change,
)


def main(output_path: str):
    """Derive the operating-income growth rate from 2013 to 2014 using the tool layer."""
    # Step 1 ─ discover which years have operating-income data
    available_years = list_years_with_metric("operating_income")
    # We expect something like [2012, 2013, 2014]

    # Step 2 ─ ensure both target years (2013 and 2014) are present
    if 2013 not in available_years or 2014 not in available_years:
        raise ValueError("Required years not found in the database for operating_income.")

    # Step 3 ─ fetch the actual metric values for the two years
    income_2014 = get_financial_metric_value(2014, "operating_income")
    income_2013 = get_financial_metric_value(2013, "operating_income")

    # Step 4 ─ compute the percentage change
    growth_rate_str = calculate_percentage_change(income_2014, income_2013, decimal_places=1)

    # Step 5 ─ write the answer to the designated output file
    with open(output_path, "w") as f:
        f.write(growth_rate_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute operating-income growth rate from 2013 to 2014 using provided tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
