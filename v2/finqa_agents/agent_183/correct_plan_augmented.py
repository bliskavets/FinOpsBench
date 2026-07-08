import argparse
from tools_augmented import (
    get_record_ids,
    sum_square_feet,
    format_percentage,
)

# Constants for the task ------------------------------------------------------
AS_OF_DATE = "2016-12-31"
FACILITY_TYPES_OF_INTEREST = ["owned", "leased"]  # "major facilities"
US_REGION = "United States"
NON_US_REGION = "Other Countries"


def compute_us_major_facilities_pct() -> str:
    """Compute the percentage (rounded) of total square-footage attributable to
    major facilities that is located in the United States as of 2016-12-31.

    The augmented database contains many extra rows (additional facility types,
    regions, and dates).  The calculation must therefore:
      1. Restrict to the *major* facility types (owned + leased).
      2. Restrict to the two relevant regions (United States vs Other Countries).
      3. Restrict to the single reporting date 2016-12-31.
    """
    us_total = 0.0
    overall_total = 0.0

    for ftype in FACILITY_TYPES_OF_INTEREST:
        # United States records
        us_ids = get_record_ids(ftype, US_REGION, AS_OF_DATE)
        us_sqft = sum_square_feet(us_ids)

        # Non-US (aggregated as "Other Countries") records
        non_us_ids = get_record_ids(ftype, NON_US_REGION, AS_OF_DATE)
        non_us_sqft = sum_square_feet(non_us_ids)

        # Accumulate
        us_total += us_sqft
        overall_total += us_sqft + non_us_sqft

    return format_percentage(us_total, overall_total)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of major facilities located in the United States (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_us_major_facilities_pct()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()