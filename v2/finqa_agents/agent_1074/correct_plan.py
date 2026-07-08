import argparse

# Import tools from tools.py
from tools import (
    get_dividend_yield_percentage,
    get_year_end_stock_price,
    compute_dividend_per_share,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step-1: obtain the 2010 dividend-yield percentage from the database
    dividend_yield_pct = get_dividend_yield_percentage(2010)  # returns 0.7

    # Step-2: obtain the 2010 stock price (encoded factual constant)
    stock_price = get_year_end_stock_price(2010)  # returns 22.97
    if stock_price is None:
        raise RuntimeError("Stock price for 2010 not found via tool")

    # Step-3: compute the dividend per share
    dividend_per_share = compute_dividend_per_share(stock_price, dividend_yield_pct)

    # Format as string with two decimal places (e.g. "0.16")
    answer_str = f"{dividend_per_share:.2f}"

    # Write answer to the designated output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
