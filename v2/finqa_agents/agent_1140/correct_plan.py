import argparse
from typing import List

# Import the high-level tools designed in tools.py
from tools import (
    list_years_with_pension_data,
    get_net_pension_cost,
    calculate_average,
)


def fetch_three_year_window(start: int, end: int) -> List[int]:
    """Return years in the inclusive range [start, end] that are present in the DB."""
    available_years = list_years_with_pension_data()
    return [year for year in available_years if start <= year <= end]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1: discover which of the required years (2017-2019) are in the database
    target_years = fetch_three_year_window(2017, 2019)
    if len(target_years) != 3:
        raise ValueError("Expected 3 consecutive years of data (2017, 2018, 2019)")

    # Step 2: gather the net pension cost for each year via the provided abstraction tool
    costs = [get_net_pension_cost(year) for year in target_years]

    # Step 3: compute the arithmetic mean with the helper tool
    avg_cost = calculate_average(costs)

    # Step 4: format to one decimal place, as in the reference answer
    answer = f"{avg_cost:.1f}"

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()