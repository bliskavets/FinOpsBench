import argparse
from tools_augmented import (
    list_regions,
    get_vehicle_count_by_region_and_year,
    compute_ratio,
)


def aggregate_across_regions(business_line: str, year: int) -> int:
    """Manually aggregate vehicle counts for *business_line* in *year*.

    Although tools_augmented already exposes a convenience function that can
    do the aggregation in one SQL call, here we deliberately take the longer
    multi-hop route to reflect how an autonomous agent might have to combine
    simpler primitives.  We first retrieve the universe of regions and then
    request the (business_line, region, year) figure for each region.
    """
    total = 0
    for region in list_regions():
        cnt = get_vehicle_count_by_region_and_year(business_line, region, year)
        total += cnt
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute the residential vs. large-container vehicle ratio"
    )
    parser.add_argument("--output", required=True, help="Path to write final answer")
    args = parser.parse_args()

    target_year = 2017  # The fiscal year that aligns with the narrative snippet.

    # --- Step 1: gather totals for each business line via multi-hop traversal ---
    residential_total = aggregate_across_regions("residential", target_year)
    large_container_total = aggregate_across_regions("large-container", target_year)

    # --- Step 2: compute the requested ratio (rounded to 2 decimals) -----------
    ratio = compute_ratio(residential_total, large_container_total, ndigits=2)

    # --- Step 3: persist the result so the evaluation harness can read it ------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(ratio))


if __name__ == "__main__":
    main()