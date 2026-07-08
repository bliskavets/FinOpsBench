import argparse
from datetime import date

from tools import (
    fetch_quarter_high_price,
    fetch_daily_closing_price,
    calculate_percentage_growth,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the share-price growth rate between Q4-2006 high and 22-Feb-2007 close."
    )
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – obtain the highest price recorded for the quarter ended
    #          December 31, 2006 (which corresponds to calendar Q4-2006).
    # ------------------------------------------------------------------
    q4_2006_high = fetch_quarter_high_price(2006, "Q4")

    # ------------------------------------------------------------------
    # Step 2 – obtain the closing share price on 2007-02-22.
    # ------------------------------------------------------------------
    closing_2007_02_22 = fetch_daily_closing_price(date(2007, 2, 22))

    # ------------------------------------------------------------------
    # Step 3 – compute the percentage growth between those two values.
    # ------------------------------------------------------------------
    growth_pct = calculate_percentage_growth(q4_2006_high, closing_2007_02_22)

    answer = f"{growth_pct}%"  # Ensure formatting matches expected answer representation

    # Persist the answer to the required output path.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
