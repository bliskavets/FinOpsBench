import argparse

from tools_augmented import (
    list_fiscal_years,
    sum_square_feet_for_country,
    sum_square_feet_worldwide,
    compute_percentage,
)


def derive_us_property_share_augmented() -> str:
    """Derive the percentage of the company’s total utilised property that is
    situated in the United States using ONLY the abstractions exposed in
    *tools_augmented.py*.
    
    The procedure mirrors the business logic found in the narrative source:
      1. Focus on fiscal-year 2019 (the year discussed in the scenario).
      2. Consider only *utilised* categories – i.e. ‘owned’ and ‘leased’.  The
         lower-level helper `sum_square_feet_for_country` already limits the
         aggregation to those via its default argument, so no extra work is
         needed here.
      3. Compute the percentage share:  (US utilised sqft) / (world utilised
         sqft) × 100, rounded to a single decimal place.
    """
    # 1. Identify the fiscal year of interest – verify that 2019 exists in the
    #    dataset rather than blindly hard-coding.
    fiscal_years = list_fiscal_years()
    if 2019 not in fiscal_years:
        raise RuntimeError("Fiscal year 2019 not present in augmented dataset – invariant broken")
    fy = 2019

    # 2. Aggregate square footage for the United States and for the world.
    us_sqft = sum_square_feet_for_country("United States", fy)
    world_sqft = sum_square_feet_worldwide(fy)

    # 3. Turn the ratio into a percentage string.
    answer = compute_percentage(us_sqft, world_sqft, precision=1)
    return answer


def main(output_path: str):
    answer = derive_us_property_share_augmented()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    main(args.output)
