import argparse
from tools import (
    list_acquisition_dates,
    get_purchase_price_million,
    get_net_tangible_assets_million,
)


TARGET_DATE = "2005-12-20"  # ISO date string for December 20, 2005


def compute_percentage(date: str) -> str:
    """Compute net tangible assets as a percentage of purchase price.

    Returns the value formatted with one decimal place and a percent sign,
    e.g. "11.1%".
    """
    purchase_price = get_purchase_price_million(date)
    net_assets = get_net_tangible_assets_million(date)

    if purchase_price is None or net_assets is None:
        raise ValueError(
            f"Missing data for acquisition date {date}: "
            f"purchase_price={purchase_price}, net_assets={net_assets}"
        )

    percentage = (net_assets / purchase_price) * 100.0
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # (Optional) Sanity-check that the target date actually exists in the DB
    if TARGET_DATE not in list_acquisition_dates():
        raise RuntimeError(f"Target acquisition date {TARGET_DATE} not found in database")

    answer = compute_percentage(TARGET_DATE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()