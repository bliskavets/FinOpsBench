import argparse
from typing import List

# Import the tools created in step-3
from tools import (
    get_healthcare_trend_rate_next_year,
    list_available_years_for_next_year_rate,
    calculate_percentage_point_difference,
)

def choose_comparison_years(available_years: List[int]):
    """Utility that decides which two consecutive years should be compared.

    For this particular task we know we need the increase *in 2017* relative to
    the prior year.  We therefore locate 2017 in the list of available years
    and pick the immediately preceding year as the baseline.  A couple of
    sanity checks are included to make the logic robust and reusable.
    """
    if 2017 not in available_years:
        raise ValueError("Year 2017 not present in available data; cannot proceed.")

    available_years_sorted = sorted(available_years)
    idx_2017 = available_years_sorted.index(2017)
    if idx_2017 == 0:
        raise ValueError("No earlier year than 2017 is stored; cannot compute difference.")

    earlier_year = available_years_sorted[idx_2017 - 1]  # e.g. 2016
    later_year = 2017
    return earlier_year, later_year


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage-point increase in the health-care cost trend rate for next year in 2017 vs. 2016.")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written.")
    args = parser.parse_args()

    # 1. Discover which years are actually available in the DB via the helper tool.
    years = list_available_years_for_next_year_rate()

    # 2. Decide which two years to compare.
    baseline_year, target_year = choose_comparison_years(years)

    # 3. Fetch the rates for both years through the DB abstraction tools.
    baseline_rate = get_healthcare_trend_rate_next_year(baseline_year)
    target_rate = get_healthcare_trend_rate_next_year(target_year)

    # 4. Compute the percentage-point difference using the calculator helper.
    difference = calculate_percentage_point_difference(target_rate, baseline_rate)

    # 5. Persist the result.
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()