import argparse
from tools import (
    list_redemption_dates_for_series,
    get_redemption_shares,
    get_redemption_price_per_share,
    calculate_total_cash_cost,
)


SERIES_NAME = "Series M Preferred Stock"


def derive_total_cash_cost(series_name: str) -> int:
    """Follow a multi-step plan using the available tools to compute total cash cost."""

    # 1) Discover all redemption dates for the target series.
    redemption_dates = list_redemption_dates_for_series(series_name)
    if not redemption_dates:
        raise ValueError(f"No redemption events found for series '{series_name}'.")

    # In this synthetic environment there is only one relevant redemption –
    # choose the first (or only) date.
    redemption_date = redemption_dates[0]

    # 2) Retrieve atomic data points for that event.
    shares = get_redemption_shares(series_name, redemption_date)
    price_per_share = get_redemption_price_per_share(series_name, redemption_date)

    if shares is None or price_per_share is None:
        raise ValueError("Incomplete redemption information retrieved from tools.")

    # 3) Compute the total cash cost.
    total_cost = calculate_total_cash_cost(shares, price_per_share)
    return total_cost


def main():
    parser = argparse.ArgumentParser(description="Compute total cash cost of PNC's Series M redemption using tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = derive_total_cash_cost(SERIES_NAME)

    # Write the answer as an integer without any formatting.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
