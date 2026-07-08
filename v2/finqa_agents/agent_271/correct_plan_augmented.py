import argparse
from tools_augmented import (
    find_company_id_by_name,
    list_subsidiary_company_ids,
    get_employment_headcount,
    sum_full_time_headcount,
)

TARGET_YEAR = 2004
TARGET_COMPANY_NAME = "entergy gulf states"
PARENT_COMPANY_NAME = "entergy corporation"


def compute_percentage(part: int, whole: int) -> int:
    """Return percentage rounded to the nearest whole number (standard rounding)."""
    if whole == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    return int(round(part / whole * 100))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1) Locate the parent (Entergy Corporation) and its subsidiaries
    parent_id = find_company_id_by_name(PARENT_COMPANY_NAME)
    if parent_id is None:
        raise ValueError("Parent company not found in database")

    subsidiary_ids = list_subsidiary_company_ids(parent_id)
    if not subsidiary_ids:
        raise ValueError("No subsidiaries found for parent company")

    # 2) Compute the total full-time headcount for all subsidiaries for 2004
    total_full_time = sum_full_time_headcount(subsidiary_ids, TARGET_YEAR)
    if total_full_time is None:
        raise ValueError("Total full-time headcount could not be determined")

    # 3) Extract the 2004 full-time headcount for Entergy Gulf States
    target_company_id = find_company_id_by_name(TARGET_COMPANY_NAME.title())
    if target_company_id is None:
        raise ValueError("Target company not found in database")

    target_headcount = get_employment_headcount(target_company_id, TARGET_YEAR, "full_time")
    if target_headcount is None:
        raise ValueError("Target company headcount missing for the specified year")

    # 4) Compute percentage
    percent = compute_percentage(target_headcount, total_full_time)
    answer = f"{percent}%"

    # 5) Write answer
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()