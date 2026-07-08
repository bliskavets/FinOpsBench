import argparse
from tools import (
    list_available_regions,
    get_berths_for_region_year,
    calculate_percentage_increase,
)


def _find_relevant_region() -> str:
    """Return the first region that has berth data for *both* 2007 and 2011.

    The database may contain many regions, not all of which have the two
    required years populated.  Because the question refers to *the* total
    percentage increase from 2007 to 2011, we assume that exactly one such
    region exists in the minimal database produced by the generator script.
    """

    for region in list_available_regions():
        try:
            # Ensure data exists for the two boundary years.
            get_berths_for_region_year(region, 2007)
            get_berths_for_region_year(region, 2011)
            return region
        except ValueError:
            # Missing data for one of the years – continue searching.
            continue

    raise RuntimeError("No region found with berth data for both 2007 and 2011.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in berths from 2007 to 2011."
    )
    parser.add_argument("--output", required=True, help="File where the answer is written")
    args = parser.parse_args()

    # Step 1: Identify which region we should analyse.
    region = _find_relevant_region()

    # Step 2: Fetch the berth counts for the boundary years.
    berths_2007 = get_berths_for_region_year(region, 2007)
    berths_2011 = get_berths_for_region_year(region, 2011)

    # Step 3: Compute the percentage increase using the provided utility tool.
    pct_increase = calculate_percentage_increase(berths_2007, berths_2011)

    answer = f"{pct_increase}%"

    # Step 4: Persist the answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
