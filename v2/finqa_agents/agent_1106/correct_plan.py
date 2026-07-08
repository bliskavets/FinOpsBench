import argparse
from typing import List

# Import the public tools created in tools.py
from tools import list_snapshot_dates, get_share_count_on


def _pick_relevant_dates(dates: List[str]):
    """Return the (start_date, end_date) tuple we need for the 2011 change.

    *start_date*  -> the last snapshot in 2010 (should be 2010-12-31)
    *end_date*    -> the last snapshot in 2011 (should be 2011-12-31)
    """
    year_to_latest = {}
    for d in dates:
        year = d[:4]
        # keep the lexicographically largest date within each year (that will be the latest)
        if (year not in year_to_latest) or (d > year_to_latest[year]):
            year_to_latest[year] = d

    start_date = year_to_latest.get("2010")
    end_date = year_to_latest.get("2011")

    if start_date is None or end_date is None:
        raise RuntimeError("Required snapshot dates for 2010 or 2011 are missing in the DB.")

    return start_date, end_date


def compute_2011_change() -> int:
    """Compute the change in non-vested incentive/performance unit shares during 2011.

    The calculation is:
        change = shares_on_2011-12-31 − shares_on_2010-12-31
    """
    # 1) Discover what snapshot dates are available.
    dates = list_snapshot_dates()

    # 2) Select the snapshots that delimit the year 2011.
    start_date, end_date = _pick_relevant_dates(dates)

    # 3) Retrieve the share counts for those two dates.
    start_shares = get_share_count_on(start_date)
    end_shares = get_share_count_on(end_date)

    # 4) Compute and return the net change (in thousands of shares).
    return end_shares - start_shares


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    change = compute_2011_change()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
