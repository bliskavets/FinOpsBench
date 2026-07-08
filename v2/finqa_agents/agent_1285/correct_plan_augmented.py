import argparse
from tools_augmented import (
    get_discovery_series_info,
    get_security_id,
    get_latest_observation_date,
    get_cumulative_total_return,
    calculate_percent_outperformance,
)


def main():
    """Derive the required percentage out-performance using the augmented tool
    set.  The reasoning path mirrors what an agent would have to follow in the
    harder environment created by `synthetic_db_generator_augmented.py`.

    Steps:
        1. Retrieve meta-data for all Discovery share classes and locate the
           one whose *letter* is "C".
        2. Translate both the C-series ticker and the benchmark ticker
           ("s&p 500") into their internal `security_id` values.
        3. Ask the database for the most recent date on which the metric
           "cumulative_total_return" is available.  This keeps the logic free
           of any hard-coded calendar dates.
        4. With the `security_id`s and the date, fetch the cumulative returns
           for (a) the C-series share class and (b) the S&P 500.
        5. Compute how much the C-series out-performed the index, express it
           as a percentage, and round to the nearest integer in the same
           disclosure style as the original filing (e.g. "209%").
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – locate the Discovery Series C ticker.
    series_info = get_discovery_series_info()
    c_ticker = None
    for entry in series_info:
        if entry["letter"].upper() == "C":
            c_ticker = entry["ticker"]
            break
    if c_ticker is None:
        raise RuntimeError("Could not find ticker for Discovery Series C.")

    # Step 2 – translate tickers to internal security IDs.
    c_sid = get_security_id(c_ticker)          # Discovery Series C
    sp_sid = get_security_id("s&p 500")       # Benchmark index

    # Step 3 – determine the latest observation date for cumulative returns.
    latest_date = get_latest_observation_date()

    # Step 4 – fetch the cumulative total return values.
    c_value = get_cumulative_total_return(c_sid, latest_date)
    sp_value = get_cumulative_total_return(sp_sid, latest_date)

    # Step 5 – compute percentage out-performance.
    percent = calculate_percent_outperformance(c_value, sp_value)
    answer = f"{round(percent)}%"  # round to nearest integer per filing style

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()