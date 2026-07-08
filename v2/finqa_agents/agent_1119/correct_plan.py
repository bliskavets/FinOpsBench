import argparse
from typing import List

# Import the high-level tools created in step 3
from tools import (
    list_available_net_revenue_years,
    get_net_revenue_for_year,
    calculate_difference,
)


def pick_comparison_years(years: List[int]) -> tuple[int, int]:
    """Helper that selects the two consecutive years to compare.

    For this particular scenario we know the database only contains 2003 and
    2004.  To keep the logic generic (in case more years are added later), we
    pick the chronologically last two years available.
    """
    if len(years) < 2:
        raise ValueError("Need at least two years of data to compute a change.")

    years_sorted = sorted(years)
    return years_sorted[-2], years_sorted[-1]  # (older, newer)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Discover which fiscal years are present in the database.
    # ------------------------------------------------------------------
    available_years = list_available_net_revenue_years()

    # ------------------------------------------------------------------
    # 2️⃣  Decide which two years we want to compare (2003 vs 2004).
    # ------------------------------------------------------------------
    year_old, year_new = pick_comparison_years(available_years)

    # ------------------------------------------------------------------
    # 3️⃣  Retrieve net-revenue figures for the two years separately.
    # ------------------------------------------------------------------
    revenue_old = get_net_revenue_for_year(year_old)
    revenue_new = get_net_revenue_for_year(year_new)

    # ------------------------------------------------------------------
    # 4️⃣  Compute the net change using the dedicated arithmetic tool.
    # ------------------------------------------------------------------
    net_change = calculate_difference(revenue_new, revenue_old)

    # ------------------------------------------------------------------
    # 5️⃣  Persist the answer as a string with one decimal place.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{net_change:.1f}")


if __name__ == "__main__":
    main()