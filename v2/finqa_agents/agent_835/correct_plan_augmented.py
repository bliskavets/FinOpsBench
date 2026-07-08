import argparse
import math

from tools_augmented import (
    list_regions,
    get_region_id,
    list_years,
    get_calendar_year_id,
    list_plan_type_codes,
    get_plan_type_id,
    get_expense,
    compute_average,
)

"""
This module contains the *ground-truth* procedural solution for the sample
question when used against the **augmented** synthetic database and toolset.
It is intentionally verbose – every hop that an autonomous agent is expected
to discover is made explicit:

    1. discover that "U.K." is a valid region → obtain its surrogate id
    2. confirm the calendar years 2016–2018 exist → map to internal ids
    3. discover that the correct plan-type code is "DC" → obtain its id
    4. fetch the amount for each (region, year, plan-type) combination
    5. compute the arithmetic mean and truncate to two decimals

The final numeric answer (43.66) is **not** hard-coded – it is derived solely
through calls to the public helpers in *tools_augmented.py*.
"""

TARGET_REGION_NAME = "U.K."
YEARS_OF_INTEREST = [2016, 2017, 2018]
PLAN_TYPE_CODE = "DC"  # Defined Contribution


def truncate_to_two_decimals(value: float) -> float:
    """Truncate (not round) the supplied float to two decimal places."""
    return math.floor(value * 100) / 100.0


def main(output_path: str):
    # ------------------------------------------------------------------
    # Hop 1 – make sure the region exists and obtain its primary-key id
    # ------------------------------------------------------------------
    if TARGET_REGION_NAME not in list_regions():
        raise ValueError(f"Region '{TARGET_REGION_NAME}' not present in DB")
    region_id = get_region_id(TARGET_REGION_NAME)

    # ------------------------------------------------------------------
    # Hop 2 – resolve calendar-year ids (verify data presence while at it)
    # ------------------------------------------------------------------
    available_years = set(list_years())
    missing = set(YEARS_OF_INTEREST) - available_years
    if missing:
        raise ValueError(f"DB lacks data for calendar years: {sorted(missing)}")
    year_id_map = {yr: get_calendar_year_id(yr) for yr in YEARS_OF_INTEREST}

    # ------------------------------------------------------------------
    # Hop 3 – identify the plan-type id for defined-contribution plans
    # ------------------------------------------------------------------
    if PLAN_TYPE_CODE not in list_plan_type_codes():
        raise ValueError(f"Plan-type code '{PLAN_TYPE_CODE}' not found in DB")
    plan_type_id = get_plan_type_id(PLAN_TYPE_CODE)

    # ------------------------------------------------------------------
    # Hop 4 – retrieve the factual amounts for each year
    # ------------------------------------------------------------------
    expenses = []
    for yr in YEARS_OF_INTEREST:
        amt = get_expense(region_id, year_id_map[yr], plan_type_id)
        expenses.append(amt)

    # ------------------------------------------------------------------
    # Hop 5 – aggregate
    # ------------------------------------------------------------------
    avg_expense = compute_average(expenses)
    answer = truncate_to_two_decimals(avg_expense)

    # Persist so the evaluation harness can consume it
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
