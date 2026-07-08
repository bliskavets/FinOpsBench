import argparse

from tools import (
    list_available_dates_for_ticker,
    get_cumulative_return_on_date,
    calculate_percentage_growth,
)


def derive_citi_growth():
    """Derive overall percentage growth of Citi cumulative total return (2010→2015).

    The procedure deliberately relies only on the abstracted helper tools, mimicking how an
    autonomous agent would have to reason:

    1. Discover which date entries exist for the ticker.
    2. Identify the rows that correspond to the beginning (2010) and end (2015) of the period.
    3. Query the concrete return values for those two dates.
    4. Calculate percentage growth using the dedicated utility function.
    """

    # 1. Fetch all available observation dates for CITI
    dates = list_available_dates_for_ticker("CITI")

    # 2. Select the required boundary dates (we assume exactly one row per year end)
    start_date_candidates = [d for d in dates if d.endswith("2010")]
    end_date_candidates = [d for d in dates if d.endswith("2015")]

    if not start_date_candidates:
        raise ValueError("No starting 2010 data found for CITI.")
    if not end_date_candidates:
        raise ValueError("No ending 2015 data found for CITI.")

    start_date = start_date_candidates[0]
    end_date = end_date_candidates[0]

    # 3. Retrieve the cumulative return values for those two dates
    start_value = get_cumulative_return_on_date("CITI", start_date)
    end_value = get_cumulative_return_on_date("CITI", end_date)

    # 4. Compute overall growth
    growth_percentage = calculate_percentage_growth(start_value, end_value)

    return growth_percentage


def main():
    parser = argparse.ArgumentParser(description="Compute Citi five-year cumulative return growth.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = derive_citi_growth()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
