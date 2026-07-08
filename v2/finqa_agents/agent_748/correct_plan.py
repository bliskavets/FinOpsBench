import argparse
from datetime import date

from tools import (
    find_quarter_id,
    get_low_price_by_quarter_id,
    get_closing_price,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1 – locate the database row that corresponds to the fourth quarter of 2004.
    q4_2004_id = find_quarter_id(2004, "Q4")

    # Step 2 – retrieve the LOW trading price recorded for that quarter.
    low_price_q4_2004 = get_low_price_by_quarter_id(q4_2004_id)

    # Step 3 – obtain the stock closing price on 18 March 2005.
    closing_price_mar_18_2005 = get_closing_price(date(2005, 3, 18).isoformat())

    # Step 4 – compute the percentage growth between the two prices.
    growth_percentage = calculate_percentage_change(low_price_q4_2004, closing_price_mar_18_2005)

    # The expected formatting for the answer is something like "23.7%".
    answer = f"{growth_percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()