import argparse
from typing import List, Tuple
from pathlib import Path

# Public tool-layer (augmented)
from tools_augmented import (
    list_all_plan_names,
    list_years_for_plan_category,
    fetch_trend_rate,
    calculate_percentage_point_difference,
)

TARGET_CATEGORY = "next_year"       # Assumed health-care cost trend rate *for next year*
TARGET_PLAN_FALLBACK = "U.S. Retiree"  # What we *expect* the DB to contain

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _normalised(s: str) -> str:
    """Return a lower-cased string stripped of periods and excess spaces."""
    return s.lower().replace(".", "").strip()


def select_relevant_plan(plans: List[str]) -> str:
    """Return the plan corresponding to the U.S. retiree health-care plan.

    Heuristics used:
    1. First try an exact, case-sensitive match on the *common* spelling.
    2. Otherwise, look for a plan whose *normalised* form contains both the
       tokens "us" and "retiree" (periods and capitalisation ignored).
    3. If still not found, raise – the calling code can decide what to do.
    """
    # 1️⃣  Quick exact match (fast-path)
    if TARGET_PLAN_FALLBACK in plans:
        return TARGET_PLAN_FALLBACK

    # 2️⃣  Fuzzy contains-logic
    for p in plans:
        norm = _normalised(p)
        if "us" in norm and "retiree" in norm:
            return p  # return *original* capitalisation from DB

    # 3️⃣  Give up
    raise ValueError("Unable to locate the U.S. Retiree plan in the database.")


def determine_year_pair(years: List[int]) -> Tuple[int, int]:
    """Given a list of calendar years that have data, return (earlier, later)
    for the transition into 2017.  Falls back gracefully if list unsorted."""
    if 2017 not in years:
        raise ValueError("Dataset does not include year 2017 – cannot compute required delta.")

    yrs_sorted = sorted(years)
    idx_2017 = yrs_sorted.index(2017)
    if idx_2017 == 0:
        raise ValueError("There is no year prior to 2017 in the dataset – insufficient data.")

    return yrs_sorted[idx_2017 - 1], 2017  # (earlier, later)


# ---------------------------------------------------------------------------
# Main driver
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage-point increase in the assumed health-care cost trend rate for *next year* between 2016 and 2017 using the AUGMENTED tool-suite.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    # 1️⃣  Discover available plans (robust to an empty list)
    plans = list_all_plan_names()

    try:
        target_plan = select_relevant_plan(plans)
    except ValueError:
        # Fallback – attempt to use the canonical plan name directly.  This
        # also helps when the plan table wasn’t seeded for some reason but the
        # trend-rate rows *do* exist.
        target_plan = TARGET_PLAN_FALLBACK

    # 2️⃣  Identify which years have NEXT_YEAR data for that plan.
    years_available = list_years_for_plan_category(target_plan, TARGET_CATEGORY)
    if not years_available:
        raise RuntimeError(f"No '{TARGET_CATEGORY}' data found for plan '{target_plan}'.")

    # 3️⃣  Choose the comparison pair (e.g. 2016 → 2017)
    earlier_year, later_year = determine_year_pair(years_available)

    # 4️⃣  Retrieve the numeric rates
    rate_earlier = fetch_trend_rate(target_plan, TARGET_CATEGORY, earlier_year)
    rate_later   = fetch_trend_rate(target_plan, TARGET_CATEGORY, later_year)

    # 5️⃣  Compute the delta (percentage-points)
    diff_pp = calculate_percentage_point_difference(rate_later, rate_earlier)

    # 6️⃣  Persist
    Path(args.output).write_text(str(diff_pp))


if __name__ == "__main__":
    main()