import argparse
from typing import List

from tools import list_available_debt_maturity_years, get_debt_maturity_amount


START_YEAR = 2009
END_YEAR = 2011


def filter_years(years: List[int], start: int, end: int) -> List[int]:
    """Return only those years that fall within [start, end] inclusive."""
    return [y for y in years if start <= y <= end]


def main():
    parser = argparse.ArgumentParser(
        description="Compute total debt maturities between 2009 and 2011 (inclusive) using provided tools"
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be stored")
    args = parser.parse_args()

    # Step 1: discover all years for which the DB has data
    available_years = list_available_debt_maturity_years()

    # Step 2: keep only the years of interest (2009–2011)
    relevant_years = filter_years(available_years, START_YEAR, END_YEAR)

    # Sanity-check: make sure we actually have every year we need
    expected_years = set(range(START_YEAR, END_YEAR + 1))
    if set(relevant_years) != expected_years:
        missing = expected_years - set(relevant_years)
        raise ValueError(f"Missing maturity data for years: {sorted(missing)}")

    # Step 3: fetch each year’s amount and accumulate
    total = 0
    for year in relevant_years:
        amount = get_debt_maturity_amount(year)
        total += amount

    # Step 4: write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total))


if __name__ == "__main__":
    main()
