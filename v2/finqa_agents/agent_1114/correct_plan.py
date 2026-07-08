import argparse
from tools import (
    get_interest_and_dividend_income,
    get_total_other_income_and_expense,
)


def compute_interest_share(year: int) -> int:
    """Return the share of interest & dividend income in total other income as a whole-number %."""
    interest = get_interest_and_dividend_income(year)
    total = get_total_other_income_and_expense(year)

    if interest is None or total is None:
        raise ValueError(f"Data for year {year} are missing in the database.")
    if total == 0:
        raise ZeroDivisionError("Total other income and expense is zero; cannot compute percentage.")

    # Round to the nearest whole number – the report rounds 200.6 → 201.
    return round(interest / total * 100)


def main(output_path: str):
    # The question asks specifically for 2010.
    answer = compute_interest_share(2010)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of interest & dividend income in 2010.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)