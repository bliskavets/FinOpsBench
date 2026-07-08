import argparse
import re
from tools_augmented import (
    list_reporting_years,
    get_year_end_case_count,
    calculate_net_change,
    summarise_year_movements,
)


def find_year(labels, pattern):
    """Return first integer year from *labels* matching the regex *pattern*."""
    rx = re.compile(pattern)
    for yr in labels:
        if rx.search(str(yr)):
            return yr
    raise ValueError(f"No year matching pattern {pattern} found")


def compute_via_balances(begin_year: int, end_year: int) -> int:
    """Compute net change using beginning/ending balances."""
    begin_cnt = get_year_end_case_count(begin_year)
    end_cnt = get_year_end_case_count(end_year)
    return calculate_net_change(begin_cnt, end_cnt)


def compute_via_movements(target_year: int) -> int:
    """Compute net change using the sum of activity movements for *target_year*."""
    movements = summarise_year_movements(target_year)
    # Sum all signed quantities.
    return sum(movements.values())


def main():
    parser = argparse.ArgumentParser("Derive net change in asbestos cases for 2010 (augmented DB)")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Discover available reporting years.
    years_available = list_reporting_years()

    # 2. Identify the two consecutive years we need: 2009 and 2010.
    begin_year = find_year(years_available, r"2009")
    end_year = find_year(years_available, r"2010")

    # 3a. Primary method – use end-of-year balances.
    net_change_bal = compute_via_balances(begin_year, end_year)

    # 3b. Secondary method – sanity-check via activity movements.
    net_change_mov = compute_via_movements(end_year)

    assert net_change_bal == net_change_mov, (
        "Mismatch between balance-based and movement-based calculations"
    )

    # 4. Persist answer.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(net_change_bal))


if __name__ == "__main__":
    main()