import argparse
from tools_augmented import (
    get_year_id,
    get_interest_and_dividend_income_by_year_id,
    get_total_other_income_and_expense_by_year_id,
)


def compute_interest_share_percentage(year: int) -> int:
    """Return rounded whole-number percentage of interest&dividend income in total other income for `year`."""
    # 1) Resolve the surrogate key for the fiscal period -------------------
    year_id = get_year_id(year)
    if year_id is None:
        raise ValueError(f"Year {year} is not present in the database.")

    # 2) Fetch the two monetary figures via the augmented helper tools -----
    interest_income = get_interest_and_dividend_income_by_year_id(year_id)
    total_other_income = get_total_other_income_and_expense_by_year_id(year_id)

    if interest_income is None:
        raise ValueError(f"Missing interest & dividend income for {year}.")
    if total_other_income is None:
        raise ValueError(f"Missing total other income & expense for {year}.")
    if total_other_income == 0:
        raise ZeroDivisionError("Total other income & expense is zero; cannot compute percentage.")

    # 3) Compute the share and round to the nearest whole number -----------
    percentage = round(interest_income / total_other_income * 100)
    return int(percentage)


def main(output_path: str):
    answer = compute_interest_share_percentage(2010)
    # Persist the answer as plain text so the test harness can pick it up.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using augmented tool-set.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
