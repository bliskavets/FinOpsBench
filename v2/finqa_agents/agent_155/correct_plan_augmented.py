import argparse

# Import the richer toolkit that talks to the augmented DB
from tools_augmented import (
    list_periods_for_year,
    find_period_id,
    get_average_price_by_period_id,
    calculate_percentage_change,
)


TARGET_YEAR = 2009
OCT_PERIOD_LABEL = "october 1-31 2009"
DEC_PERIOD_LABEL = "december 1-31 2009"


def fetch_average_price(period_label: str) -> float:
    """Utility that resolves *period_label* → id → average price (must exist)."""
    pid = find_period_id(period_label)
    if pid is None:
        raise ValueError(f"Unknown period label: {period_label!r}")

    price = get_average_price_by_period_id(pid)
    if price is None:
        raise ValueError(f"Average price missing for period {period_label!r}")
    return price


def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate in average share price from Oct to Dec 2009 using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    # (Optional) sanity-check: make sure both target periods exist for the year 2009
    periods_2009 = [p.lower() for p in list_periods_for_year(TARGET_YEAR)]
    if OCT_PERIOD_LABEL.lower() not in periods_2009 or DEC_PERIOD_LABEL.lower() not in periods_2009:
        raise RuntimeError("The required periods are not present in the 2009 disclosure list.")

    # Retrieve average prices via explicit multi-hop path
    oct_price = fetch_average_price(OCT_PERIOD_LABEL)
    dec_price = fetch_average_price(DEC_PERIOD_LABEL)

    # Calculate percentage growth, rounded to a single decimal place
    growth_pct = calculate_percentage_change(oct_price, dec_price, decimals=1)

    answer = f"{growth_pct}%"  # format exactly as expected

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
