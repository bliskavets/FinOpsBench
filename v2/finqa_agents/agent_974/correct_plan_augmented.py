import argparse
from typing import List

from tools_augmented import (
    get_revenue_exposure_currencies,
    get_impact_for_currency_year,
)

"""correct_plan_augmented.py
--------------------------------
This script implements the *gold* reasoning path for the **augmented**
synthetic environment.

Desired answer:  Difference in *total impact* between 2015 and 2014 (in
millions of USD), computed as  
    total_impact_2015 – total_impact_2014

How we obtain the totals (multi-hop path):
1. Ask `get_revenue_exposure_currencies()` for the canonical list of
   currencies that must be included when computing the KPI.  This hides
   the actual codes from the caller and avoids hard-coding them.
2. For each of those currencies and for each target year (2014, 2015)
   fetch the individual impact figure via
   `get_impact_for_currency_year(code, year)`.
3. Aggregate per year by summing the four figures.
4. Take the difference (step 3 for 2015 minus step 3 for 2014).
5. Persist the numeric answer (as a string) to the path supplied via the
   `--output` CLI argument.
"""


def compute_total_for_year(year: int, codes: List[str]) -> int:
    """Sum impact across *codes* for the given *year*."""
    return sum(get_impact_for_currency_year(code, year) for code in codes)


def main(output_path: str):
    # 1. Discover which currencies to include in the aggregation.
    currency_codes = get_revenue_exposure_currencies()

    # 2. Compute yearly totals.
    total_2014 = compute_total_for_year(2014, currency_codes)
    total_2015 = compute_total_for_year(2015, currency_codes)

    # 3. Calculate the requested difference.
    diff = total_2015 - total_2014

    # 4. Persist result.
    with open(output_path, "w") as f:
        f.write(str(diff))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer for the augmented synthetic environment.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    main(args.output)