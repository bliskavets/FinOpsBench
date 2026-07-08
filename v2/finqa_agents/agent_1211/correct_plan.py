import argparse
from typing import List

# Import the abstracted helper-tools that sit on top of the SQLite DB.
from tools import (
    list_years_with_tax_benefit,
    get_tax_benefit_for_year,
    calculate_average,
)


def main():
    parser = argparse.ArgumentParser(description="Execute the reference plan to answer the question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # --- Step-1: Discover all fiscal years that contain a tax-benefit figure ---
    years: List[int] = list_years_with_tax_benefit()

    # --- Step-2: Retrieve the tax-benefit number for each year ---
    yearly_values: List[float] = [get_tax_benefit_for_year(yr) for yr in years]

    # --- Step-3: Calculate the arithmetic mean (rounded to 2 decimals as expected) ---
    average_value: float = calculate_average(yearly_values)

    # --- Step-4: Persist the final answer as a plain string ---
    with open(args.output, "w") as f:
        f.write(str(average_value))


if __name__ == "__main__":
    main()
