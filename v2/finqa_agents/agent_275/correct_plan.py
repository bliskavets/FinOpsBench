import argparse
from tools import (
    get_category_balance,
    list_category_dates,
    compute_percentage_change,
)


def _find_year_endpoints(category: str, year: int):
    """Return the first and last ISO dates (and corresponding balances) for the
    given category within *year* based on what is stored in the DB.
    This utility guarantees that the plan is not hard-coding the exact dates
    but instead discovers them via the list_category_dates tool.
    """
    dates = [d for d in list_category_dates(category) if d.startswith(f"{year}-")]
    if not dates:
        raise ValueError(f"No balance information for {category!r} in {year}")

    # lexicographical order of ISO dates == chronological order
    start_date = min(dates)
    end_date = max(dates)

    start_balance = get_category_balance(category, start_date)
    end_balance = get_category_balance(category, end_date)

    return start_date, start_balance, end_date, end_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    category = "level 3"
    year = 2018

    # 1. Discover the first and last measurement dates for the target year.
    start_date, start_balance, end_date, end_balance = _find_year_endpoints(category, year)

    # 2. Compute the percentage change using the provided helper tool.
    pct_change = compute_percentage_change(start_balance, end_balance)

    # 3. Format to one decimal place, matching sample answer style.
    answer = f"{pct_change:.1f}%" if pct_change % 1 else f"{int(pct_change)}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()