import argparse
from tools import (
    get_total_dividends_declared,
    list_dividend_quarters,
    get_quarterly_dividend_per_share,
)


def compute_number_of_shares_millions(fiscal_year: int = 2012) -> float:
    """Return the number of common shares (in millions) that received dividends.

    Steps
    -----
    1. Retrieve the aggregate cash amount paid as dividends for the year
       (already expressed in *millions* of USD).
    2. Discover which quarters have dividend declarations using
       ``list_dividend_quarters``.
    3. For each quarter, fetch the per-share dividend (USD), then sum them to
       get the *annual* per-share dividend.
    4. Shares (in millions) = total_dividends_millions_usd / annual_per_share_usd
    5. Round the result to one decimal place (matches 10-K presentation).
    """

    # Step 1 – aggregate dividends (millions USD)
    total_div_mn = get_total_dividends_declared(fiscal_year)

    # Step 2 – discover relevant quarters (enforces an extra hop)
    quarters = list_dividend_quarters(fiscal_year)

    # Step 3 – obtain per-share dividends for each quarter and accumulate
    annual_per_share = 0.0
    for q in quarters:
        annual_per_share += get_quarterly_dividend_per_share(fiscal_year, q)

    # Step 4 – compute shares outstanding (in millions)
    shares_mn = total_div_mn / annual_per_share

    # Step 5 – round to one decimal place
    return round(shares_mn, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the number of common stock shares (in millions) that received dividends in 2012."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer_value = compute_number_of_shares_millions(2012)

    with open(args.output, "w") as fp:
        fp.write(str(answer_value))


if __name__ == "__main__":
    main()