import argparse

from tools_augmented import (
    get_segment_id,
    get_account_id,
    get_segment_account_value,
    calculate_percentage_increase,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent increase in the utility's other income from 2005 to 2006 (augmented DB version)"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1. Resolve human-readable labels to internal IDs.
    # ------------------------------------------------------------------
    utility_segment_id = get_segment_id("Utility")
    other_income_account_id = get_account_id("Other Income")

    # ------------------------------------------------------------------
    # Step 2. Retrieve the raw figures for 2005 and 2006.
    # ------------------------------------------------------------------
    other_income_2005 = get_segment_account_value(
        utility_segment_id, other_income_account_id, 2005
    )
    other_income_2006 = get_segment_account_value(
        utility_segment_id, other_income_account_id, 2006
    )

    # ------------------------------------------------------------------
    # Step 3. Compute the percentage increase.
    # ------------------------------------------------------------------
    percent_change = calculate_percentage_increase(other_income_2005, other_income_2006)

    # ------------------------------------------------------------------
    # Step 4. Format the result exactly as required (one decimal + "%").
    # ------------------------------------------------------------------
    answer = format_percentage(percent_change, decimals=1)

    # ------------------------------------------------------------------
    # Step 5. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
