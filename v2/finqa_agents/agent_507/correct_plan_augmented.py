import argparse
from tools_augmented import (
    list_region_codes,
    get_facility_ids_for_region,
    get_facility_type_code,
    manufacturing_type_codes,
)


def _count_manufacturing_facilities(region_code: str, mfg_type_set: set[str]) -> int:
    """Helper that counts manufacturing plants (ex-warehouses) in *region_code*."""
    ids = get_facility_ids_for_region(region_code, include_inactive=False)
    return sum(1 for fid in ids if get_facility_type_code(fid) in mfg_type_set)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be stored."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which facility type codes actually represent *real*
    #    manufacturing plants according to the disclosure.  We do *not*
    #    assume prior knowledge – we query the helper tool.
    # ------------------------------------------------------------------
    manufacturing_types = set(manufacturing_type_codes())  # e.g. {"FULLY_INTEGRATED", ...}

    # ------------------------------------------------------------------
    # 2. Compute the EU manufacturing count (numerator).
    # ------------------------------------------------------------------
    eu_manufacturing = _count_manufacturing_facilities("EU", manufacturing_types)

    # ------------------------------------------------------------------
    # 3. Compute the global manufacturing count (denominator).
    #    We do this the "long" way on purpose: enumerate every active region
    #    and sum their individual manufacturing counts.  This makes the
    #    reasoning path multi-hop even though a direct tool exists.
    # ------------------------------------------------------------------
    total_manufacturing = 0
    for region in list_region_codes():
        total_manufacturing += _count_manufacturing_facilities(region, manufacturing_types)

    # ------------------------------------------------------------------
    # 4. Calculate the percentage share, rounded to one decimal place.
    # ------------------------------------------------------------------
    percentage = round(eu_manufacturing / total_manufacturing * 100, 1)
    answer = f"{percentage}%"  # Expected to be "28.3%"

    # ------------------------------------------------------------------
    # 5. Persist the answer for the test harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
