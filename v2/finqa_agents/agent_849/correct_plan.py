import argparse
from tools import (
    list_stock_tickers,
    get_latest_reporting_date,
    get_cumulative_return_on_date,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover which tickers are available in the database.
    # ------------------------------------------------------------------
    tickers = list_stock_tickers()

    # We expect DISCB (Series-B) and SP500 to be present.  Let us locate
    # them programmatically so that the solution does not rely on hard-
    # coding positions or a particular ordering.
    try:
        b_series_ticker = next(t for t in tickers if t.upper() == "DISCB")
        benchmark_ticker = next(t for t in tickers if t.upper() == "SP500")
    except StopIteration:
        raise RuntimeError(
            "Expected tickers 'DISCB' and 'SP500' to be present in the DB."
        )

    # ------------------------------------------------------------------
    # 2) Find the last date for which performance numbers are available.
    # ------------------------------------------------------------------
    last_date = get_latest_reporting_date()  # e.g. "2018-12-31"

    # ------------------------------------------------------------------
    # 3) Pull the cumulative-return index for both Series-B and S&P 500.
    # ------------------------------------------------------------------
    b_series_return = get_cumulative_return_on_date(b_series_ticker, last_date)
    sp500_return = get_cumulative_return_on_date(benchmark_ticker, last_date)

    # ------------------------------------------------------------------
    # 4) Decide which one performed better over the full five-year span.
    # ------------------------------------------------------------------
    beat = b_series_return > sp500_return
    answer = "yes" if beat else "no"

    # ------------------------------------------------------------------
    # 5) Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
