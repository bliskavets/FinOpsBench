import argparse
from decimal import Decimal, ROUND_HALF_UP
from tools import (
    get_available_years,
    get_total_conduit_assets,
    calculate_percentage_change,  # we will reuse the helper from tools for consistency
)


def pick_comparable_years() -> tuple[int, int]:
    """Return (newest_year, previous_year) given the years available in the DB."""
    years = sorted(get_available_years())
    if len(years) < 2:
        raise ValueError("Need at least two years of data to compute a percentage change.")
    return years[-1], years[-2]  # newest, previous


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # 1. Work out which two years to compare (2008 vs 2007 in our synthetic DB)
    new_year, old_year = pick_comparable_years()

    # 2. Fetch total conduit-asset amounts for both years (in billions USD)
    new_total = get_total_conduit_assets(new_year)
    old_total = get_total_conduit_assets(old_year)

    # 3. Compute the percentage change using the helper provided in tools.py
    answer = calculate_percentage_change(new_total, old_total)

    # 4. Persist the answer so that the test harness can evaluate it later
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
