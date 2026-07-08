import argparse

from tools_augmented import (
    get_company_id,
    get_line_item_id,
    fetch_amount,
    calculate_percentage_change,
)


def main():
    """Derive the percentage change in Adobe's 'Other Assets' from FY-2008
    to FY-2009 using the *augmented* tool-set.

    The answer is rounded to one decimal place and persisted to the file
    specified via --output.
    """
    parser = argparse.ArgumentParser(
        description="Compute growth rate of 'Other Assets' for Adobe from 2008 to 2009 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve textual labels to internal dimension identifiers.
    # ------------------------------------------------------------------
    adobe_id = get_company_id("Adobe Systems Incorporated")
    other_assets_id = get_line_item_id("Other Assets")

    # ------------------------------------------------------------------
    # 2. Fetch the numeric facts for the two fiscal years involved.
    # ------------------------------------------------------------------
    amount_2008 = fetch_amount(adobe_id, other_assets_id, 2008)
    amount_2009 = fetch_amount(adobe_id, other_assets_id, 2009)

    # ------------------------------------------------------------------
    # 3. Compute the percentage change (decline) and format the result.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(new_value=amount_2009, old_value=amount_2008)
    pct_change_rounded = round(pct_change, 1)
    answer = f"{pct_change_rounded}%"

    # ------------------------------------------------------------------
    # 4. Persist to the designated output file.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
