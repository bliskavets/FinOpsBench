import argparse
from tools import (
    get_expected_dividends_next_twelve_months,
    get_latest_dividend_announcement,
    calculate_annual_dividend_per_share,
)


def compute_outstanding_shares() -> int:
    """Compute the outstanding number of shares as of 31-Dec-2017.

    Steps
    -----
    1. Fetch the company-reported cash amount it expects to pay as common-stock dividends
       over the next twelve months (in millions USD).
    2. Retrieve the most recent dividend announcement to obtain the per-share dividend
       and its payment frequency.
    3. Annualise the per-share dividend using the frequency (e.g. quarterly ⇒ ×4).
    4. Outstanding shares (in millions) = expected total dividend (millions USD) ÷ annual
       dividend per share (USD).
    5. Convert from millions of shares to an absolute share count and round to the
       nearest whole share.
    """

    # 1. Total dividend cash that will be paid (in millions USD)
    expected_dividends_mm = get_expected_dividends_next_twelve_months()

    # 2. Latest dividend per-share information
    _date, dividend_per_share, frequency = get_latest_dividend_announcement()

    # 3. Annualise the per-share dividend
    annual_dividend_per_share = calculate_annual_dividend_per_share(dividend_per_share, frequency)

    # 4. Compute outstanding shares (in millions)
    shares_outstanding_mm = expected_dividends_mm / annual_dividend_per_share

    # 5. Convert to absolute number of shares and round
    shares_outstanding = round(shares_outstanding_mm * 1_000_000)
    return int(shares_outstanding)


def main():
    parser = argparse.ArgumentParser(description="Compute outstanding shares using available tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_outstanding_shares()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()