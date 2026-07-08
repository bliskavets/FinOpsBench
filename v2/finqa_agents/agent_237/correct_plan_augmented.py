import argparse
from tools_augmented import (
    list_calendar_years,
    get_period_ids_for_year,
    get_period_label,
    has_reported_balance,
    get_reported_balance,
)


def _select_may31_period_id(year: int) -> int:
    """Return the period_id whose label contains "may 31" for the given year.

    Multi-hop logic used:
    1. Discover available years (list_calendar_years).
    2. Fetch period ids for the chosen year (get_period_ids_for_year).
    3. Fetch labels for those ids (get_period_label).
    4. Pick the one that references the specific fiscal date ("may 31").
    """
    # ensure the year exists at all
    if year not in list_calendar_years():
        raise ValueError(f"No valuation data for calendar year {year}")

    for pid in get_period_ids_for_year(year):
        label = get_period_label(pid).lower()
        if "may 31" in label:
            return pid
    raise ValueError(f"Did not find a 'may 31' period for calendar year {year}")


def compute_net_change_2014_to_2015() -> int:
    """Compute the net change in valuation allowance between 2014 and 2015.

    The figure is defined as:
        reported_balance(2015-05-31) – reported_balance(2014-05-31)
    """
    pid_2014 = _select_may31_period_id(2014)
    pid_2015 = _select_may31_period_id(2015)

    # Sanity check that we have reported (non-adjusted) balances
    if not has_reported_balance(pid_2014):
        raise RuntimeError("Missing reported balance for 2014 period")
    if not has_reported_balance(pid_2015):
        raise RuntimeError("Missing reported balance for 2015 period")

    bal_2014 = get_reported_balance(pid_2014)
    bal_2015 = get_reported_balance(pid_2015)

    return bal_2015 - bal_2014


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    result = compute_net_change_2014_to_2015()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()