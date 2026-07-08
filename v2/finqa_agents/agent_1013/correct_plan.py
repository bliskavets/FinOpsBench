import argparse

from tools import (
    list_quarter_periods_for_year,
    get_high_price,
    get_low_price,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Correct plan: compute the percentage change in share price from the lowest "
            "to the highest for the quarter ended June 30, 2004, using only publicly "
            "exposed tools."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer string must be written.")
    args = parser.parse_args()

    # Step 1 – Discover which textual periods exist for 2004.
    periods_2004 = list_quarter_periods_for_year(2004)

    # We do a case-insensitive lookup for the quarter that ends on June 30.
    target_period = None
    for p in periods_2004:
        if "june 30" in p.lower():
            target_period = p
            break

    if target_period is None:
        raise RuntimeError("Could not locate the period that ends on June 30, 2004.")

    # Step 2 – Retrieve the high and low prices for that quarter.
    high_price = get_high_price(2004, target_period)
    low_price = get_low_price(2004, target_period)

    # Step 3 – Compute the percentage change from low to high.
    pct_change = compute_percentage_change(low_price, high_price, decimal_places=1)

    # Step 4 – Format the answer exactly as required.
    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
