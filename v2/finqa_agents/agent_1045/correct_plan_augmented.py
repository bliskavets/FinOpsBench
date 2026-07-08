import argparse

from tools_augmented import (
    get_available_dividend_forecast_periods,
    get_forecast_id_by_description,
    get_metric_value_for_forecast,
    get_announcement_id_from_forecast,
    get_dividend_details,
    convert_periodic_to_annual,
)


def compute_outstanding_shares() -> int:
    """Compute the company’s shares outstanding as of 31-Dec-2017 using the
    augmented tool-set.  The logic deliberately walks through multiple hops to
    stitch the necessary data together.

    Steps
    -----
    1. Discover which dividend-forecast periods are available and pick the one
       that matches “next twelve months”.
    2. Retrieve the forecast ID and use it to pull the expected cash amount
       that will be paid as dividends over that period (in millions USD).
    3. From the same forecast, obtain the ID of the dividend announcement on
       which it is based, then look up that announcement to fetch the per-share
       dividend amount and its payment frequency.
    4. Convert the periodic per-share dividend into an annualised figure.
    5. Outstanding shares (in millions) = expected total dividend $mm ÷ annual
       dividend per share $.
    6. Convert from millions of shares to an absolute share count and round to
       the nearest whole share.
    """

    # 1. Ensure the required forecast period exists (defensive, not strictly necessary)
    available_periods = [p.lower() for p in get_available_dividend_forecast_periods()]
    target_period = "next twelve months"
    if target_period not in available_periods:
        raise ValueError("Required forecast period not found in DB")

    # 2. Pull the numeric forecast value (in millions USD)
    forecast_id = get_forecast_id_by_description(target_period)
    total_dividends_mm = get_metric_value_for_forecast(forecast_id, "total_dividends")

    # 3. Get the related dividend announcement and its details
    announcement_id = get_announcement_id_from_forecast(forecast_id)
    _ann_date, dividend_per_share, frequency = get_dividend_details(announcement_id)

    # 4. Annualise the per-share dividend
    annual_dividend_per_share = convert_periodic_to_annual(dividend_per_share, frequency)

    # 5. Compute shares outstanding (in millions)
    shares_outstanding_mm = total_dividends_mm / annual_dividend_per_share

    # 6. Convert to absolute share count and round
    shares_outstanding = round(shares_outstanding_mm * 1_000_000)
    return int(shares_outstanding)


def main():
    parser = argparse.ArgumentParser(description="Compute outstanding shares using augmented tool-set.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_outstanding_shares()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
