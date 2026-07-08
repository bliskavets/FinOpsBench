import argparse
from decimal import Decimal, ROUND_HALF_UP

from tools import (
    fetch_closing_price_on_date,
    fetch_holders_of_record_on_date,
)


# ------------------------------------------------------------
# Core deterministic plan (no agentic reasoning)
# ------------------------------------------------------------

def compute_market_value(symbol: str, date: str) -> str:
    """Return the formatted market value for *symbol* on *date*.

    Market value = last reported closing price × number of holders of record.
    Both inputs are retrieved via domain-specific tools.
    """
    # 1. Get the inputs from the database via tools
    price_float = fetch_closing_price_on_date(symbol, date)  # e.g. 78.97
    holders_int = fetch_holders_of_record_on_date(symbol, date)  # e.g. 28

    # 2. Perform the multiplication with cents-level precision
    price = Decimal(str(price_float))
    holders = Decimal(holders_int)
    market_value = (price * holders).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return f"$ {market_value}"


def main():
    parser = argparse.ArgumentParser(description="Compute MKTX market value on 2015-02-20 using tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Fixed parameters for the current question
    symbol = "MKTX"
    date = "2015-02-20"

    answer = compute_market_value(symbol, date)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
