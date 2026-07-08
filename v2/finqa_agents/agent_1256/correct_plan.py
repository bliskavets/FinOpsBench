import argparse

from tools import (
    get_tier1_common_basel_i,
    get_aoci_adjustments_afs_pension_opeb,
    compute_percentage,
)

def main():
    """Compute the requested percentage for the 2012 disclosure and write it out."""
    parser = argparse.ArgumentParser(
        description="Correct plan for computing AOCI adjustment percentage (Step 4)."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # Year in question
    year = 2012

    # 1. Fetch needed numerical inputs via the provided tools
    tier1_common = get_tier1_common_basel_i(year)
    aoci_adjustments = get_aoci_adjustments_afs_pension_opeb(year)

    # 2. Compute the percentage (rounded to 1 decimal place)
    answer = compute_percentage(aoci_adjustments, tier1_common, decimals=1)

    # 3. Persist and echo the answer
    with open(args.output, "w") as f:
        f.write(answer)

    # Optional: print to STDOUT for human runs
    print(answer)


if __name__ == "__main__":
    main()