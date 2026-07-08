import argparse
from typing import List

from tools import (
    get_years_with_option_data,
    get_expected_volatility_for_year,
    average_numbers,
)


def compute_average_expected_volatility(start_year: int, end_year: int) -> float:
    """Retrieve expected-volatility assumptions from the DB for the supplied
    year range and return their arithmetic mean.
    """
    years: List[int] = get_years_with_option_data(start_year, end_year)
    if not years:
        raise ValueError("No data found for the specified year range.")
    vols = [get_expected_volatility_for_year(y) for y in years]
    return average_numbers(vols)


def main() -> str:
    # Problem statement: average the expected volatility for 2007-2009 (inclusive).
    avg_vol = compute_average_expected_volatility(2007, 2009)
    # Format to two-decimal percent, e.g. 36.83%
    return f"{avg_vol:.2f}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Produce the correct answer for the average expected volatility question."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer_str = main()
    with open(args.output, "w") as fp:
        fp.write(answer_str)
