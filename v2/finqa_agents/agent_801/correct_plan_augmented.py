import argparse
from typing import Optional

from tools_augmented import (
    find_locations_by_city,
    list_facilities_for_location,
    get_net_square_footage,
)


AS_OF_DATE = "2015-12-31"


def pick_facility_with_net_sqft(facility_ids, date: str) -> Optional[int]:
    """Return the first facility id that has a net-sqft measurement for the date."""
    for fid in facility_ids:
        try:
            # Probe – if the call succeeds we return the id
            _ = get_net_square_footage(fid, date)
            return fid
        except Exception:
            continue
    return None


def compute_ratio(city_a: str, city_b: str, date: str = AS_OF_DATE) -> float:
    """Compute the Alpharetta-to–Jersey City net-square-footage ratio."""
    # 1. Resolve city -> location_id
    loc_a_ids = find_locations_by_city(city_a)
    loc_b_ids = find_locations_by_city(city_b)
    if not loc_a_ids or not loc_b_ids:
        raise ValueError("Could not resolve one of the cities to a location id.")

    # In our synthetic data each city appears exactly once, so take the first.
    loc_a, loc_b = loc_a_ids[0], loc_b_ids[0]

    # 2. From location -> facilities
    facs_a = list_facilities_for_location(loc_a)
    facs_b = list_facilities_for_location(loc_b)

    # 3. Identify a facility for each city that holds the relevant measurement
    fac_a = pick_facility_with_net_sqft(facs_a, date)
    fac_b = pick_facility_with_net_sqft(facs_b, date)
    if fac_a is None or fac_b is None:
        raise ValueError("Failed to find net_sqft measurements for one of the facilities.")

    # 4. Retrieve the square-footage values
    sqft_a = get_net_square_footage(fac_a, date)
    sqft_b = get_net_square_footage(fac_b, date)

    # 5. Compute and round to 2 decimals
    return round(sqft_a / sqft_b, 2)


def main(output_path: str):
    ratio = compute_ratio("alpharetta", "jersey city")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()
    main(args.output)