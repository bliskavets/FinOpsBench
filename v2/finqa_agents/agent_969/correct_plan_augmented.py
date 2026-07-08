import argparse

from tools_augmented import (
    fetch_region_id,
    fetch_reserve_type_id,
    fetch_reserve_volume,
    calculate_percentage,
)


def main():
    """Compute the percentage of proved-undeveloped reserves that U.S. Onshore
    represents within North America as of year-end 2010 using the *augmented*
    tool set.

    Logical steps (mirrors the chain an agent should follow):
        1. Resolve human-readable names (regions & reserve-type) into internal
           numeric identifiers.
        2. Retrieve the reserve volumes (in MMboe) for each region for 2010.
        3. Calculate the percentage share and format it with one decimal place.
        4. Persist the result to the file path supplied via --output.
    """
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute 2010 PUD reserve share"
    )
    parser.add_argument(
        "--output", required=True, help="Destination file for the computed answer"
    )
    args = parser.parse_args()

    # ----------------------------
    # 1. Resolve identifiers
    # ----------------------------
    us_onshore_id = fetch_region_id("US Onshore")
    na_id = fetch_region_id("North America")
    pud_type_id = fetch_reserve_type_id("Proved Undeveloped")

    target_year = 2010

    # ----------------------------
    # 2. Retrieve volumes (MMboe)
    # ----------------------------
    us_onshore_vol = fetch_reserve_volume(us_onshore_id, pud_type_id, target_year)
    na_vol = fetch_reserve_volume(na_id, pud_type_id, target_year)

    # ----------------------------
    # 3. Percentage computation
    # ----------------------------
    result = calculate_percentage(us_onshore_vol, na_vol, decimals=1)

    # ----------------------------
    # 4. Persist answer
    # ----------------------------
    with open(args.output, "w") as f_out:
        f_out.write(result)


if __name__ == "__main__":
    main()
