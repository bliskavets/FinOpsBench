import argparse
from typing import List
from tools import (
    list_year_end_dates,
    get_security_year_end_value,
    calculate_percentage_change,
)


def select_period_years(year_strings: List[str]) -> (int, int):
    """Given a sorted list of YYYY-MM-DD strings, pick the first and last year.

    The table in the scenario always stores year-end (31-Dec) observations.  For
    a *five-year period ended Dec-31-2013* we interpret the task as comparing
    the initial investment value at 2008-12-31 with its value at 2013-12-31
    (five 12-month intervals).
    """
    if not year_strings:
        raise ValueError("No dates available for security – cannot compute period.")

    start_year = int(year_strings[0][:4])  # earliest year
    end_year = int(year_strings[-1][:4])   # latest year
    return start_year, end_year


def main():
    parser = argparse.ArgumentParser(description="Compute the cumulative TSR for DISCA using tools")
    parser.add_argument("--output", required=True, help="File to write the answer into")
    args = parser.parse_args()

    security = "disca"

    # 1. Discover which year-end observations exist for DISCA.
    date_strings = list_year_end_dates(security)  # e.g. ["2008-12-31", ..., "2013-12-31"]

    # 2. Decide which two years define the five-year period.
    start_year, end_year = select_period_years(date_strings)

    # 3. Retrieve the index values for those two dates.
    start_value = get_security_year_end_value(security, start_year)
    end_value = get_security_year_end_value(security, end_year)

    # 4. Calculate the cumulative percentage change.
    cumulative_pct = calculate_percentage_change(start_value, end_value)

    # 5. Format to two decimal places with a percent sign.
    answer = f"{cumulative_pct:.2f}%"

    # 6. Persist result.
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()