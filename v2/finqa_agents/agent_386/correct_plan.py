import argparse
from datetime import datetime

from tools import list_aoci_report_dates, get_aoci_total


def select_year_end_date(dates, year):
    """Pick the reporting date that falls in the given *calendar* year and is
    the **latest** within that year.

    Parameters
    ----------
    dates : List[str]
        All available reporting dates in ISO format (YYYY-MM-DD).
    year : int
        Calendar year of interest.

    Returns
    -------
    str
        The latest date (ISO string) inside the requested year.
    """
    # Convert to datetime for easy comparison
    dt_objs = [datetime.strptime(d, "%Y-%m-%d") for d in dates]
    # Keep only those in requested year
    year_dates = [d for d in dt_objs if d.year == year]
    if not year_dates:
        raise ValueError(f"No reporting dates found for year {year}")
    # Return the latest date in that year
    latest = max(year_dates)
    return latest.strftime("%Y-%m-%d")


def compute_net_change_2015():
    """Compute the net change in accumulated other comprehensive income (AOCI)
    during calendar year 2015.

    Net change = closing balance 2015-12-26  –  opening balance 2014-12-27.
    """
    all_dates = list_aoci_report_dates()

    # Identify the relevant year-end dates
    opening_date = select_year_end_date(all_dates, 2014)
    closing_date = select_year_end_date(all_dates, 2015)

    # Fetch balances via tools
    opening_balance = get_aoci_total(opening_date)
    closing_balance = get_aoci_total(closing_date)

    # Net change for the year (in millions of USD)
    return closing_balance - opening_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    net_change = compute_net_change_2015()
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
