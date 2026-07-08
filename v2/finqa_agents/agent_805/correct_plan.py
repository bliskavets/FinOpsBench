import argparse
from typing import List

# Import the public tools that an agent would normally use
from tools import (
    list_available_years,
    get_net_sales_millions,
    compute_average,
    round_to_int,
)


TARGET_YEARS: List[int] = [2011, 2012, 2013]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which fiscal years are available in the database.
    # ------------------------------------------------------------------
    available_years = list_available_years()

    # ------------------------------------------------------------------
    # 2. Keep only the years we care about (2011-2013).  We purposefully do
    #    the filtering in Python to demonstrate that the agent needs to
    #    combine multiple tool calls instead of relying on a single SQL
    #    query.
    # ------------------------------------------------------------------
    relevant_years = [year for year in TARGET_YEARS if year in available_years]
    if len(relevant_years) != len(TARGET_YEARS):
        missing = sorted(set(TARGET_YEARS) - set(relevant_years))
        raise ValueError(f"Missing data for years: {missing}")

    # ------------------------------------------------------------------
    # 3. Fetch net sales (in millions) for each year one by one.
    # ------------------------------------------------------------------
    sales_figures = [get_net_sales_millions(year) for year in relevant_years]

    # ------------------------------------------------------------------
    # 4. Compute the arithmetic mean and round it to the nearest integer.
    # ------------------------------------------------------------------
    average_sales = compute_average(sales_figures)
    average_sales_rounded = round_to_int(average_sales)

    # ------------------------------------------------------------------
    # 5. Persist the final answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(str(average_sales_rounded))


if __name__ == "__main__":
    main()
