import argparse
from pathlib import Path
import sys

# Import the public tools created in tools.py
from tools import (
    fetch_quarter_high,
    fetch_daily_close,
    percentage_change,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested growth rate using the available tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Obtain the highest share price for the quarter ended Dec-31-2007
    # ------------------------------------------------------------------
    highest_q4_2007 = fetch_quarter_high(year=2007, quarter="Q4")
    if highest_q4_2007 is None:
        sys.exit("Quarterly high for 2007 Q4 not found in database.")

    # ------------------------------------------------------------------
    # 2. Obtain the closing share price on 2008-02-29
    # ------------------------------------------------------------------
    closing_price_feb_29_2008 = fetch_daily_close("2008-02-29")
    if closing_price_feb_29_2008 is None:
        sys.exit("Closing price for 2008-02-29 not found in database.")

    # ------------------------------------------------------------------
    # 3. Compute the percentage change from the quarterly high to the closing
    #    price (this is what the question asks for:   from -> to )
    # ------------------------------------------------------------------
    growth_rate_str = percentage_change(from_price=highest_q4_2007, to_price=closing_price_feb_29_2008, round_to=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer so that the evaluation harness can pick it up
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(growth_rate_str)


if __name__ == "__main__":
    main()
