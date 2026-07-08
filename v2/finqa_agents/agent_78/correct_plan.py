import argparse
from pathlib import Path

# Import the public tools that the future agent will also have access to
from tools import (
    list_addition_years,
    get_additions_amount_by_year,
    compute_average,
)

def solve() -> int:
    """Follow the same tool-based route that an agent is expected to use.

    1. Discover which fiscal years contain *additions* data.
    2. For each of those years obtain the numeric amount.
    3. Compute the arithmetic mean of the collected amounts.
    """
    years = list_addition_years()

    # The question explicitly refers to 2006-2009.  The additions are recorded
    # **after** the closing balance of the preceding year, therefore the years
    # we need are the ones present in the database (2007-2009).  If the DB ever
    # contained extra years we would still filter to the requested range.
    years_of_interest = [y for y in years if 2006 < y <= 2009]

    additions_values = [get_additions_amount_by_year(y) for y in years_of_interest]

    average_value = compute_average(additions_values)

    # The correct answer is reported as an integer (no decimals).
    return int(average_value)


def main():
    parser = argparse.ArgumentParser(description="Compute the average additions using provided tools.")
    parser.add_argument("--output", required=True, help="File in which the answer will be stored.")
    args = parser.parse_args()

    answer = solve()

    output_path = Path(args.output)
    output_path.write_text(str(answer), encoding="utf-8")


if __name__ == "__main__":
    main()
