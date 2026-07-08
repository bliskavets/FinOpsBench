import argparse
from datetime import datetime

from tools_augmented import (
    list_available_report_dates,
    list_components_for_date,
    get_component_balance,
)


def pick_latest_date_for_year(dates, year):
    """Return the latest ISO date string that falls within *year*."""
    dt_objs = [datetime.strptime(d, "%Y-%m-%d") for d in dates]
    year_dates = [d for d in dt_objs if d.year == year]
    if not year_dates:
        raise ValueError(f"No report dates found for year {year}")
    return max(year_dates).strftime("%Y-%m-%d")


def compute_total_for_date(report_date: str) -> int:
    """Sum all component balances for the given report date."""
    comps = list_components_for_date(report_date)
    total = 0
    for c in comps:
        total += get_component_balance(report_date, c)
    return total


def compute_net_change_2015() -> int:
    # 1. Discover which dates are available
    all_dates = list_available_report_dates()

    # 2. Identify opening (2014 year-end) and closing (2015 year-end) dates
    opening_date = pick_latest_date_for_year(all_dates, 2014)
    closing_date = pick_latest_date_for_year(all_dates, 2015)

    # 3. Aggregate component balances for both dates
    opening_total = compute_total_for_date(opening_date)
    closing_total = compute_total_for_date(closing_date)

    # 4. Net change during 2015
    return closing_total - opening_total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = str(compute_net_change_2015())
    with open(args.output, "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()
