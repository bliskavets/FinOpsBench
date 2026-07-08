import argparse
from tools import (
    get_series_to_ticker_map,
    get_latest_report_date,
    get_cumulative_return_on_date,
    calculate_percent_outperformance,
)


def main():
    """Deterministically derive the answer using the publicly exposed tools.

    Logic steps (mirrors what a reasoning agent must do):
        1. Map the requested share-class series ("C") to its database ticker.
        2. Discover the latest report date that exists in the dataset so the
           code does not hard-code 2012-12-31.
        3. Look up the cumulative total return for (a) the C-series security
           and (b) the S&P 500 on that date.
        4. Compute the percentage by which the C-series out-performed the
           S&P 500.
        5. Round to the nearest integer and attach a percent sign per the
           disclosure style in the filing (e.g. "209%").
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # Step 1 – translate series letter to ticker.
    series_map = get_series_to_ticker_map()
    c_ticker = series_map["C"]  # "disck"

    # Step 2 – determine the latest available report date dynamically.
    latest_date = get_latest_report_date()  # expected "2012-12-31"

    # Step 3 – fetch cumulative return values for C series and S&P 500.
    c_value = get_cumulative_return_on_date(c_ticker, latest_date)
    sp_value = get_cumulative_return_on_date("s&p 500", latest_date)

    # Step 4 – compute out-performance percentage.
    percent = calculate_percent_outperformance(c_value, sp_value)

    # Step 5 – round and format.
    answer = f"{round(percent)}%"

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
