import argparse
from typing import List

from tools import list_rms_financial_years, get_rms_net_sales


def select_relevant_years(all_years: List[int]) -> List[int]:
    """Filter the years so that we only keep 2014–2016 inclusive.

    The question explicitly asks for the average between 2014 and 2016, so any
    other years potentially present in the database should be ignored.
    """
    return [y for y in all_years if 2014 <= y <= 2016]


def compute_average_net_sales(years: List[int]) -> int:
    """Compute the rounded average (nearest integer) of RMS net sales for the supplied years."""
    if not years:
        raise ValueError("No years provided for average calculation")

    total = 0
    for year in years:
        sales = get_rms_net_sales(year)
        total += sales
    avg = total / len(years)
    # Round to nearest integer as in reference answer
    return int(round(avg))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Discover which financial years exist in the DB.
    all_years = list_rms_financial_years()

    # 2. Keep only 2014–2016 as requested in the problem statement.
    target_years = select_relevant_years(all_years)

    # 3. Compute the average RMS net sales for these years.
    answer = compute_average_net_sales(target_years)

    # 4. Persist the answer as a string.
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
