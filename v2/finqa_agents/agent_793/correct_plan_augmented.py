import argparse
from tools_augmented import (
    list_preferred_stock_series,
    list_redemption_events_for_security,
    get_event_metric_value,
    multiply_numbers,
)

# Constants we know from the scenario / question wording
TARGET_SERIES_KEYWORD = "Series M"  # we will search for the series that contains this keyword
TARGET_ACTION_DATE = "2012-12-10"   # the specific redemption date referenced in the question


def locate_series_m() -> str:
    """Return the exact security name that corresponds to the Series M preferred stock."""
    for name in list_preferred_stock_series():
        if TARGET_SERIES_KEYWORD.lower() in name.lower():
            return name
    raise ValueError("Could not find Series M preferred stock in the list of securities.")


def pick_correct_redemption_date(series_name: str) -> str:
    """Select the redemption event date that matches the question context."""
    events = list_redemption_events_for_security(series_name)
    for action_date, description in events:
        if action_date == TARGET_ACTION_DATE:
            return action_date
    # Fallback: pick the earliest date (should still be the 2012 event in our dataset)
    if events:
        return events[0][0]
    raise ValueError(f"No redemption events found for security '{series_name}'.")


def compute_total_cash_cost(series_name: str, action_date: str) -> int:
    """Retrieve atomic metrics and compute total cash cost via the multiply_numbers tool."""
    shares = get_event_metric_value(series_name, action_date, "shares")
    price_per_share = get_event_metric_value(series_name, action_date, "price_per_share")

    if shares is None or price_per_share is None:
        raise ValueError("Necessary metrics missing for the chosen redemption event.")

    return multiply_numbers(shares, price_per_share)


def main():
    parser = argparse.ArgumentParser(description="Derive total cash cost for PNC Series M redemption using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final numeric answer")
    args = parser.parse_args()

    # Step-1: Identify the exact name of the Series M preferred stock.
    series_name = locate_series_m()

    # Step-2: Choose the redemption event on 2012-12-10.
    action_date = pick_correct_redemption_date(series_name)

    # Step-3: Fetch metrics & multiply.
    total_cost = compute_total_cash_cost(series_name, action_date)

    # Persist the answer to disk.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_cost))


if __name__ == "__main__":
    main()
