import argparse

from tools_augmented import (
    get_tier1_common_basel_i,
    get_aoci_adjustments_afs_pension_opeb,
    compute_percentage,
)

def main():
    """Compute the requested percentage using the *augmented* toolset and DB."""
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute AOCI adjustment percentage."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the answer will be written.",
    )
    args = parser.parse_args()

    # Context for the question
    entity_name = "JPMorgan Chase & Co."
    year = 2012

    # Step-1: retrieve the Tier-1 Common capital under Basel-I rules
    tier1_common = get_tier1_common_basel_i(entity_name, year)

    # Step-2: retrieve the specific AOCI adjustment (AFS securities & Pension/OPEB)
    aoci_adjustment = get_aoci_adjustments_afs_pension_opeb(entity_name, year)

    # Step-3: compute the percentage (rounded to one decimal place)
    answer = compute_percentage(aoci_adjustment, tier1_common, decimals=1)

    # Persist answer
    with open(args.output, "w") as f:
        f.write(answer)

    # Also print for interactive runs (optional)
    print(answer)


if __name__ == "__main__":
    main()