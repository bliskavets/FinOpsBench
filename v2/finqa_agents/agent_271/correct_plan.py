import argparse
import math
from tools import (
    list_companies_with_full_time_counts,
    get_company_full_time_headcount,
    get_overall_full_time_headcount,
)


def compute_percentage(part: int, whole: int) -> int:
    """Return percentage rounded to nearest whole number (standard rounding)."""
    if whole == 0:
        raise ValueError("Total (denominator) cannot be zero when computing percentage.")
    return int(round(part / whole * 100))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # Step-1: discover which companies we have data for (illustrates multi-hop capability)
    companies = list_companies_with_full_time_counts()

    target_company = "entergy gulf states"
    if target_company not in companies:
        raise ValueError(f"{target_company} not found in database companies list: {companies}")

    # Step-2: fetch required numeric figures through dedicated tools
    company_count = get_company_full_time_headcount(target_company)
    total_full_time = get_overall_full_time_headcount()

    if company_count is None or total_full_time is None:
        raise ValueError("Necessary head-count data missing from database.")

    # Step-3: compute percentage and format answer
    percent = compute_percentage(company_count, total_full_time)
    answer = f"{percent}%"  # expected output format

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
