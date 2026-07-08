import argparse
import os
from typing import List

# Import tools that wrap the SQLite database
from tools import (
    get_metric_id,
    get_metric_value_for_year,
    compute_average,
    get_year_range,
)


def fetch_proceeds_values(metric_name: str, start_year: int, end_year: int) -> List[float]:
    """Return a list with the metric's numeric values for each year in the inclusive
    range [start_year, end_year].
    """
    metric_id = get_metric_id(metric_name)
    years = get_year_range(start_year, end_year)
    return [get_metric_value_for_year(metric_id, yr) for yr in years]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average proceeds from sales of property and equipment (2015–2017)"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # 1. Gather the required values through the provided tools (multi-hop path)
    metric_name = "proceeds_from_sales_of_property_and_equipment"
    proceeds_values = fetch_proceeds_values(metric_name, 2015, 2017)

    # 2. Compute the arithmetic mean rounded to 2 decimals
    avg_proceeds = compute_average(proceeds_values, round_to=2)

    # 3. Persist the answer so the autograder can read it
    with open(args.output, "w") as f:
        f.write(str(avg_proceeds))


if __name__ == "__main__":
    main()
