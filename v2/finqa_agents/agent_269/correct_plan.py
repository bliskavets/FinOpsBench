import argparse
import math

# Import the public tools that abstract the underlying database.
from tools import (
    get_adjusted_effective_tax_rate,
)


def calculate_variation(year1: int, year2: int) -> float:
    """Return absolute variation in adjusted effective tax rate between two years.

    Parameters
    ----------
    year1, year2 : int
        Fiscal years (e.g., 2019, 2018).

    Returns
    -------
    float
        Absolute variation rounded to one decimal place.
    """
    rate1 = get_adjusted_effective_tax_rate(year1)
    rate2 = get_adjusted_effective_tax_rate(year2)
    variation = abs(rate1 - rate2)
    # Round to one decimal, consistent with financial reporting precision
    return round(variation, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute variation of adjusted effective tax rate between 2018 and 2019.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Years in question
    YEAR_2019 = 2019
    YEAR_2018 = 2018

    variation = calculate_variation(YEAR_2019, YEAR_2018)
    answer = f"{variation}%"  # Include the percent sign to match expected answer format

    # Persist the answer so that the grader can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
