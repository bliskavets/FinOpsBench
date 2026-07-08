import argparse
from tools_augmented import (
    list_acquisition_dates,
    get_acquisition_id,
    get_financial_metric,
)

# Question context: “on december 20 , 2005 what was the percent of the net tangible assets acquired to the purchase price”
# Target ISO-8601 date string
TARGET_DATE = "2005-12-20"

# Metric names as stored in acquisition_financials table
PURCHASE_METRIC = "purchase_price"
NTA_METRIC = "net_tangible_assets"


def compute_ratio(date: str) -> str:
    """Return net tangible assets as % of purchase price for the given date.

    The calculation fetches the acquisition_id first and then retrieves the two
    required financial metrics via separate tool calls (2-hop retrieval).
    """
    # Ensure date exists (helps catch typos early)
    if date not in list_acquisition_dates():
        raise ValueError(f"No acquisition recorded on {date}")

    acq_id = get_acquisition_id(date)
    if acq_id is None:
        raise RuntimeError(f"Failed to retrieve acquisition_id for {date}")

    purchase_price = get_financial_metric(acq_id, PURCHASE_METRIC)
    net_assets = get_financial_metric(acq_id, NTA_METRIC)

    if purchase_price is None or net_assets is None:
        raise RuntimeError(
            f"Missing financial metrics for acquisition_id={acq_id}: "
            f"purchase_price={purchase_price}, net_assets={net_assets}"
        )

    percentage = (net_assets / purchase_price) * 100.0
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_ratio(TARGET_DATE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()