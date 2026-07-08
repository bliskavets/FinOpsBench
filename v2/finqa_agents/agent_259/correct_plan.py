import argparse
from tools import list_period_labels, get_effective_price, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage change in effective price per share from December 2011 to July 2012 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the two period labels we need.
    # ------------------------------------------------------------------
    period_labels = list_period_labels()

    # Find labels that mention the two reference dates.
    label_dec_2011 = next(lbl for lbl in period_labels if "december 2011" in lbl.lower())
    label_jul_2012 = next(lbl for lbl in period_labels if "july 2012" in lbl.lower())

    # ------------------------------------------------------------------
    # 2. Retrieve the effective prices for these periods.
    # ------------------------------------------------------------------
    price_dec_2011 = get_effective_price(label_dec_2011)
    price_jul_2012 = get_effective_price(label_jul_2012)

    # ------------------------------------------------------------------
    # 3. Compute the percentage change, rounded to one decimal place.
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(price_dec_2011, price_jul_2012, decimal_places=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()