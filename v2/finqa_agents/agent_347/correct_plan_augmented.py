import argparse

from tools_augmented import (
    get_region_canonical_name,
    get_latest_metric_value,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Hand-crafted solution that uses the *augmented* toolset to answer the finance scenario question."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the computed answer will be stored"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------
    # STEP 1 – Resolve canonical region names from commonly used aliases
    # ---------------------------------------------------------------
    us_alias = "US & Canada"     # an alias, not the canonical name
    total_alias = "Total"        # another alias for the global total

    us_canonical = get_region_canonical_name(us_alias)
    total_canonical = get_region_canonical_name(total_alias)

    # ---------------------------------------------------------------
    # STEP 2 – Retrieve the *latest* door counts for each region
    # ---------------------------------------------------------------
    us_doors = get_latest_metric_value(us_canonical, "door_count")
    total_doors = get_latest_metric_value(total_canonical, "door_count")

    # ---------------------------------------------------------------
    # STEP 3 – Transform the raw numbers into the requested percentage
    # ---------------------------------------------------------------
    answer = compute_percentage(us_doors, total_doors, decimals=0)

    # ---------------------------------------------------------------
    # STEP 4 – Persist the answer so the evaluation harness can read it
    # ---------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
