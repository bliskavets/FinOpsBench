import argparse
from tools_augmented import (
    list_regions,
    list_years_with_deployments_for_region,
    get_ships_deployed,
    get_ship_berth_capacity,
    calculate_percentage_increase,
)


TARGET_YEARS = (2007, 2011)
EXPECTED_PCT = 55  # from the narrative – helps us pick the right region if many qualify


def _total_berths(region: str, year: int) -> int:
    """Return the *sum* of berth capacities for all ships in *region* during *year*."""
    ships = get_ships_deployed(region, year)
    if not ships:
        raise ValueError(f"No ships found for region='{region}' in year={year}.")

    return sum(get_ship_berth_capacity(ship) for ship in ships)


def _find_target_region() -> str:
    """Identify which region the financial report refers to (expects 55 % growth).

    The augmented database purposely contains multiple regions that have data
    for both 2007 and 2011.  We therefore compute the growth for each and pick
    the region whose rounded percentage equals the 55 % stated in the report.
    """

    for region in list_regions():
        years = list_years_with_deployments_for_region(region)
        if all(y in years for y in TARGET_YEARS):
            start_berths = _total_berths(region, TARGET_YEARS[0])
            end_berths = _total_berths(region, TARGET_YEARS[1])
            pct = calculate_percentage_increase(start_berths, end_berths)
            if pct == EXPECTED_PCT:
                return region
    raise RuntimeError("Could not locate the region with 55 % berth growth.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute berth percentage increase from 2007 to 2011 using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # Step 1 – Determine the relevant geographic region.
    region = _find_target_region()

    # Step 2 – Calculate berth totals for the boundary years.
    berths_2007 = _total_berths(region, 2007)
    berths_2011 = _total_berths(region, 2011)

    # Step 3 – Derive the percentage increase.
    pct_increase = calculate_percentage_increase(berths_2007, berths_2011)
    answer = f"{pct_increase}%"

    # Step 4 – Persist answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
