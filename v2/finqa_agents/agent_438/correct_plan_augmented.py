import argparse
from typing import List, Tuple

from tools_augmented import (
    list_debt_maturity_schedules,
    list_maturity_years,
    get_maturity_amount,
)

# ---------------------------------------------------------------------------
# Config – the time window we care about
# ---------------------------------------------------------------------------
START_YEAR = 2009
END_YEAR = 2011


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def pick_entergy_long_term_schedule(schedules: List[Tuple[int, str]]) -> int:
    """Heuristic: pick the schedule whose description *looks* like the one that
    contains Entergy-specific long-term debt maturities.

    We search for a description containing **both** the words "Entergy" and
    "Debt".  If multiple matches exist, we take the first.  If none match, we
    raise an error because the database is not in the expected state.
    """
    for schedule_id, desc in schedules:
        lowered = desc.lower()
        if "entergy" in lowered and "debt" in lowered:
            return schedule_id

    # Fallback – no obvious match found
    raise RuntimeError("Could not locate an Entergy long-term debt maturity schedule in DB")


def filter_years(years: List[int], start: int, end: int) -> List[int]:
    """Return years that fall within the inclusive [start, end] range."""
    return [y for y in years if start <= y <= end]


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute total Entergy debt maturities between 2009 and 2011 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1: discover all maturity schedules
    schedules = list_debt_maturity_schedules()

    # Step 2: pick the schedule that refers to Entergy long-term debt
    target_schedule_id = pick_entergy_long_term_schedule(schedules)

    # Step 3: enumerate the years available for that schedule
    years_available = list_maturity_years(target_schedule_id)

    # Step 4: keep only 2009–2011 inclusive and validate presence
    years_of_interest = filter_years(years_available, START_YEAR, END_YEAR)
    expected_years = set(range(START_YEAR, END_YEAR + 1))
    if set(years_of_interest) != expected_years:
        missing = expected_years - set(years_of_interest)
        raise ValueError(f"Database missing maturity data for years: {sorted(missing)}")

    # Step 5: accumulate the amounts for each of the relevant years
    total = 0
    for year in years_of_interest:
        amount = get_maturity_amount(target_schedule_id, year)
        total += amount

    # Step 6: write result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total))


if __name__ == "__main__":
    main()
