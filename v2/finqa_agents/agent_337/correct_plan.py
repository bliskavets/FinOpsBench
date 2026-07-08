import argparse
from typing import List

# Import tools we built for the environment
from tools import (
    list_available_dates,
    get_cumulative_return_for_pmi,
    get_cumulative_return_for_sp500,
)


def _pick_final_year(dates: List[str]) -> str:
    """Return the chronologically latest date string from the DB.

    Notes
    -----
    The date strings are stored in the format ``"december 31 YYYY"`` so
    we can reliably extract the trailing four–digit year and compare as
    integers.  If two entries share the same year (should not happen in
    this dataset) the first encountered date is returned.
    """
    # Extract the numeric year and keep the mapping
    year_to_date = {}
    for d in dates:
        try:
            year = int(d.split()[-1])
            year_to_date[year] = d
        except ValueError:
            # Ignore malformed rows – none expected
            pass

    latest_year = max(year_to_date.keys())
    return year_to_date[latest_year]


def compute_difference_for_latest_year() -> str:
    """Compute PMI – S&P 500 cumulative TSR difference for the latest year.

    Returns
    -------
    str
        Difference formatted with one decimal place and a percent sign.
    """
    # 1-hop: discover what dates are even available.
    dates = list_available_dates()

    # 2-hop: pick the final date we care about (five-year ending point).
    final_date = _pick_final_year(dates)

    # 3-hop: fetch each cumulative return value using dedicated tools.
    pmi_value = get_cumulative_return_for_pmi(final_date)
    sp_value = get_cumulative_return_for_sp500(final_date)

    # 4-hop: compute the difference.
    diff = pmi_value - sp_value

    diff_rounded = round(diff, 1)
    return f"{diff_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer.")
    args = parser.parse_args()

    answer = compute_difference_for_latest_year()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()