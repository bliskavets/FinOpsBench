import argparse

# Import augmented tools
from tools_augmented import (
    get_option_assumption_value,
    get_year_end_trading_date,
    get_closing_price_on_date,
    compute_dividend_per_share,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # 1. Retrieve the 2010 dividend-yield percentage (e.g. 0.7 for 0.7%)
    dividend_yield_pct = get_option_assumption_value(2010, "dividend_yield")

    # 2. Determine the last trading day of 2010 recorded in the DB
    year_end_date = get_year_end_trading_date(2010)  # expected "2010-12-31"

    # 3. Fetch the stock closing price on that date
    stock_price = get_closing_price_on_date(year_end_date)  # expected 22.97

    # 4. Compute dividend per share
    dividend_per_share = compute_dividend_per_share(stock_price, dividend_yield_pct)

    # 5. Write answer rounded to two decimals
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{dividend_per_share:.2f}")


if __name__ == "__main__":
    main()
