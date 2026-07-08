import argparse
from tools import list_available_dividend_years, get_declared_cash_dividend

# Fiscal years we care about for the question
TARGET_YEARS = {2016, 2017, 2018}

def compute_total_cash_dividend() -> float:
    """Retrieve the cash-dividend amounts for 2016-2018 (in millions) and
    return their total.
    The values are fetched through the abstraction layer defined in tools.py.
    """
    total = 0.0

    # Discover which of the target years are present in the DB
    available_years = set(list_available_dividend_years())
    missing_years = TARGET_YEARS - available_years
    if missing_years:
        raise ValueError(f"Database is missing dividend information for years: {sorted(missing_years)}")

    for year in sorted(TARGET_YEARS):
        amount = get_declared_cash_dividend(year)
        if amount is None:
            raise ValueError(f"Dividend amount for {year} unexpectedly missing in DB.")
        total += amount

    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute total cash dividends declared from 2016 to 2018 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    total_millions = compute_total_cash_dividend()

    # Format: keep single decimal place only if necessary (to match 1338.5)
    answer_str = ("{:.1f}" if total_millions % 1 else "{:.0f}").format(total_millions)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
