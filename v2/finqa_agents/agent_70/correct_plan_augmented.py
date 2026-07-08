import argparse
from typing import List
from tools_augmented import (
    get_security_id_by_ticker,
    list_year_end_dates_for_security,
    get_year_end_value,
    compute_percent_change,
)


def pick_period_years(date_strs: List[str]) -> (int, int):
    """Given a list of ISO date strings (YYYY-MM-DD) sorted ASC,
    return (start_year, end_year) representing the span we will evaluate.

    For the present scenario the five-year period ended 2013-12-31 is defined
    by the earliest and latest available observations (2008-12-31 ➜ 2013-12-31).
    """
    if not date_strs:
        raise ValueError("No date entries available for security – cannot choose years.")

    start_year = int(date_strs[0][:4])
    end_year = int(date_strs[-1][:4])
    return start_year, end_year


def main():
    parser = argparse.ArgumentParser(
        description="Compute cumulative TSR for DISCA over the five-year period using augmented tools",
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    ticker = "DISCA"

    # 1. Translate ticker ➜ internal numeric id (mandatory first hop).
    sec_id = get_security_id_by_ticker(ticker)

    # 2. Obtain every year-end date stored for that security id.
    year_end_dates = list_year_end_dates_for_security(sec_id)  # already sorted ASC

    # 3. Decide which two years bound the five-year evaluation period.
    start_year, end_year = pick_period_years(year_end_dates)

    # 4. Pull the index values for both boundary years.
    start_value = get_year_end_value(sec_id, start_year)
    end_value = get_year_end_value(sec_id, end_year)

    # 5. Compute percentage change.
    pct_change = compute_percent_change(start_value, end_value)

    # 6. Format to two-decimal-place percentage string.
    answer = f"{pct_change:.2f}%"

    # 7. Persist.
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
