import argparse
from typing import List

# Import high-level DB façade exposed to agents
from tools_augmented import (
    get_type_id_by_name,
    list_grants_for_year,
    get_grant_details,
    get_vesting_bounds,
)

TARGET_YEAR = 2017
TARGET_TYPE_NAME = "restricted_stock_and_rsu"


def pick_target_grant_id(grant_ids: List[int], target_type_id: int) -> int:
    """Return the *first* grant_id whose type matches *target_type_id*.

    The augmented database may contain many grants for the same fiscal year
    belonging to assorted categories.  We iterate until we find the one
    corresponding to restricted stock & RSUs for 2017.  If none is found we
    raise – the environment construction guarantees there is exactly one.
    """
    for gid in grant_ids:
        details = get_grant_details(gid)
        if details["type_id"] == target_type_id:
            return gid
    raise RuntimeError("Failed to locate the required grant record in DB – environment inconsistency.")


def compute_annual_comp_expense() -> float:
    """Orchestrate the multi-hop retrieval to derive the final answer."""
    # 1. Resolve human-readable grant type → internal ID.
    type_id = get_type_id_by_name(TARGET_TYPE_NAME)

    # 2. Enumerate every grant recorded for the target fiscal year.
    year_grants = list_grants_for_year(TARGET_YEAR)

    # 3. Identify the specific grant that corresponds to restricted stock & RSU.
    target_gid = pick_target_grant_id(year_grants, type_id)

    # 4. Pull the quantitative datapoints we need.
    details = get_grant_details(target_gid)
    fair_value_mil = details["fair_value_mil"]  # total grant-date fair value in millions

    low_years, high_years = get_vesting_bounds(target_gid)
    average_years = (low_years + high_years) / 2

    annual_expense = fair_value_mil / average_years

    # Round to single-decimal to match filing conventions (and expected answer)
    return round(annual_expense, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute annual compensation expense using augmented tools.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_annual_comp_expense()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
