import argparse
from typing import List

from tools import (
    list_income_tax_benefit_years,
    get_income_tax_benefit_realized,
)


def compute_average(values: List[float]) -> float:
    """Return arithmetic mean of a non-empty list of numbers."""
    if not values:
        raise ValueError("Cannot compute average of an empty list")
    return sum(values) / len(values)


def format_answer(number: float) -> str:
    """
    Format answer in the same style as accounting reports – two decimal places
    with trailing zeroes kept (e.g. 3.67).
    """
    return f"{number:.2f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # STEP 1 – discover which fiscal years have the desired metric available
    years = list_income_tax_benefit_years()

    # STEP 2 – retrieve the metric value for every discovered year
    values = [get_income_tax_benefit_realized(year) for year in years]

    # STEP 3 – compute the arithmetic average across all years
    average_value = compute_average(values)

    # STEP 4 – format and write the result
    answer_str = format_answer(average_value)

    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()