import argparse

# Import only the public tools made available in the *augmented* toolset
from tools_augmented import (
    get_region_id_by_name,
    get_facility_type_id_by_name,
    get_square_feet_millions,
    convert_ratio_to_percentage,
)


def main():
    """Compute the percentage of owned-facility square-footage to total square-footage
    in the United States for fiscal-year 2016 using only the exposed tools.

    Logical path (multi-hop)
    -----------------------
    1. Resolve the primary keys for the entities we need (region & facility types).
    2. Fetch the two numbers (owned and total) for the required year
       via the generic *get_square_feet_millions* accessor.
    3. Transform the ratio into a percentage string with one decimal place using
       the shared helper.
    4. Persist the answer to the path supplied through ``--output``.
    """

    parser = argparse.ArgumentParser(description="Correct plan using augmented tools")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # 1. Resolve foreign keys needed for the metrics query
    # -------------------------------------------------------------
    region_id = get_region_id_by_name("United States")
    owned_ftype_id = get_facility_type_id_by_name("owned")
    total_ftype_id = get_facility_type_id_by_name("total")

    # -------------------------------------------------------------
    # 2. Pull the numeric values for the target fiscal year (2016)
    # -------------------------------------------------------------
    year = 2016
    owned_sqft = get_square_feet_millions(region_id, owned_ftype_id, year)
    total_sqft = get_square_feet_millions(region_id, total_ftype_id, year)

    # -------------------------------------------------------------
    # 3. Convert to percentage string (one decimal place) per spec
    # -------------------------------------------------------------
    answer = convert_ratio_to_percentage(owned_sqft, total_sqft, decimals=1)

    # -------------------------------------------------------------
    # 4. Persist result so the test harness can read it back
    # -------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
