import argparse
from datetime import date

from tools_augmented import (
    lookup_quarter,
    fetch_price_for_quarter,
    fetch_daily_closing_price,
    calculate_percentage_growth,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute share-price growth between 2006-Q4 high and 22-Feb-2007 close using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Identify the quarter corresponding to December-31-2006.
    # ------------------------------------------------------------------
    q4_2006_meta = lookup_quarter(2006, "Q4")
    quarter_id = q4_2006_meta["id"]

    # ------------------------------------------------------------------
    # Step 2 – Retrieve the highest share price for Class-A during that
    #          quarter.
    # ------------------------------------------------------------------
    high_price_q4_2006 = fetch_price_for_quarter(quarter_id, "A", stat="high")

    # ------------------------------------------------------------------
    # Step 3 – Obtain the closing share price for Class-A on 2007-02-22.
    # ------------------------------------------------------------------
    closing_price_22feb2007 = fetch_daily_closing_price(date(2007, 2, 22), "A")

    # ------------------------------------------------------------------
    # Step 4 – Compute the percentage growth, rounded to one decimal.
    # ------------------------------------------------------------------
    growth_pct = calculate_percentage_growth(high_price_q4_2006, closing_price_22feb2007, precision=1)

    answer = f"{growth_pct}%"

    # ------------------------------------------------------------------
    # Output the answer so that the evaluation harness can verify it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
