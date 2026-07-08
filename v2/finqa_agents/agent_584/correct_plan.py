import argparse
from typing import List

from tools import (
    list_available_financial_years,
    get_net_sales_for_year,
    compute_average,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script represents the "expert" chain-of-thought that an agent could
# follow, expressed as ordinary Python code that only relies on the public
# tool layer (tools.py).  It answers the question:
#   "what were average net sales for mst in millions from 2013 to 2015?"
#
# The steps implemented are:
#   1. Discover which financial years are available via the helper tool
#      `list_available_financial_years()`.
#   2. Select the three target years 2013-2015 and fetch their individual
#      net-sales figures with `get_net_sales_for_year()`.
#   3. Compute the arithmetic mean using the helper `compute_average()`.
#   4. Round the result to the nearest integer (the expected answer format)
#      and write it to the path supplied via --output.
# ---------------------------------------------------------------------------

def _fetch_sales_for_years(years: List[int]) -> List[int]:
    """Utility that wraps repeated calls to `get_net_sales_for_year`."""
    return [get_net_sales_for_year(y) for y in years]

def main():
    parser = argparse.ArgumentParser(
        description="Compute average MST net sales (2013-2015) using public tools"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Determine which fiscal years exist in the DB (defensive coding)
    # ------------------------------------------------------------------
    available_years = set(list_available_financial_years())
    target_years = [2013, 2014, 2015]

    missing_years = [y for y in target_years if y not in available_years]
    if missing_years:
        raise ValueError(
            f"Database appears to be missing data for years: {missing_years}"
        )

    # ------------------------------------------------------------------
    # 2. Retrieve the three net-sales figures
    # ------------------------------------------------------------------
    sales_values = _fetch_sales_for_years(target_years)

    # ------------------------------------------------------------------
    # 3. Compute the average and round to the nearest integer
    # ------------------------------------------------------------------
    avg_sales = compute_average(sales_values)
    avg_sales_int = int(round(avg_sales))  # expected output is an integer

    # ------------------------------------------------------------------
    # 4. Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(avg_sales_int))


if __name__ == "__main__":
    main()