import argparse
from tools import (
    get_total_dividend_billion,
    get_dividend_per_share,
    convert_billions_to_dollars,
    convert_to_millions,
)


def calculate_outstanding_shares(company: str, year: int) -> float:
    """Return the number of outstanding shares (in millions) that received dividends."""
    # 1) Fetch the two key disclosure figures from the database
    total_dividend_billion = get_total_dividend_billion(company, year)
    per_share_dividend = get_dividend_per_share(company, year)

    # 2) Convert the total dividend figure from billions → dollars
    total_dividend_dollars = convert_billions_to_dollars(total_dividend_billion)

    # 3) Compute the raw share count (in units, not millions)
    raw_share_count = total_dividend_dollars / per_share_dividend

    # 4) Convert the share count to *millions* of shares for reporting
    share_count_millions = convert_to_millions(raw_share_count)

    return share_count_millions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Company name in the synthetic DB is "ACME"; the year of interest is 2016
    result_millions = calculate_outstanding_shares("ACME", 2016)

    # Round to one decimal place to match expected formatting (e.g., 295.4)
    result_rounded = round(result_millions, 1)

    with open(args.output, "w") as f:
        f.write(str(result_rounded))


if __name__ == "__main__":
    main()