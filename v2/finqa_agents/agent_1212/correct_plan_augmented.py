import argparse
from tools_augmented import (
    lookup_segment_id,
    get_financial_amount,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute what percent of 2006 total revenues was represented "
            "by merchant services using the *augmented* toolbox."
        )
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer should be written."
    )
    args = parser.parse_args()

    # --------------------------------------------------------------
    # STEP-1  Determine the internal IDs for the two segments we care
    #         about.  Under the augmented schema every human-readable
    #         label maps to a numeric primary key via the `segments`
    #         table, so we must resolve that first.
    # --------------------------------------------------------------
    merchant_services_id = lookup_segment_id("Merchant Services")
    total_revenues_id = lookup_segment_id("Total Revenues")

    # --------------------------------------------------------------
    # STEP-2  Pull the actual revenue amounts (stored in thousands of
    #         USD) for fiscal year 2006 for each segment id.
    # --------------------------------------------------------------
    year = 2006
    merchant_rev = get_financial_amount(year, merchant_services_id)
    total_rev = get_financial_amount(year, total_revenues_id)

    # --------------------------------------------------------------
    # STEP-3  Translate those two numbers into a percentage string –
    #         rounded to the nearest whole percent to match reporting
    #         convention.
    # --------------------------------------------------------------
    answer = calculate_percentage(merchant_rev, total_rev, round_to_whole=True)

    # --------------------------------------------------------------
    # STEP-4  Persist so the grading harness can pick it up.
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
