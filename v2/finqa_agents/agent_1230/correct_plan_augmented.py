import argparse
from tools_augmented import (
    list_categories_for_snapshot,
    get_commitment_amount_millions,
)

TARGET_DATE = "2010-12-31"
US_REGION = "US"
NON_US_REGION = "OutsideUS"  # The counterpart region that, together with US, forms the total


def compute_us_share_percentage(date: str) -> int:
    """Return the rounded percentage share that the U.S. region represents
    of *total* credit commitments for the selected snapshot date.

    The computation path intentionally walks through the granular category
    level in order to demonstrate a multi–hop use of the available tools:

    1. Discover which commitment *categories* are recorded for the date.
    2. For each category, fetch the U.S. amount and the Outside-U.S. amount
       separately.
    3. Aggregate across categories.
    4. Derive the percentage and round to the nearest integer.
    """
    categories = list_categories_for_snapshot(date)

    total_us = 0
    total_all = 0

    for cat in categories:
        us_amt = get_commitment_amount_millions(date, cat, US_REGION)
        o_amt = get_commitment_amount_millions(date, cat, NON_US_REGION)

        total_us += us_amt
        total_all += us_amt + o_amt

    if total_all == 0:
        raise ValueError("Database appears to contain no data for the specified snapshot date.")

    pct = round(total_us / total_all * 100)
    return pct


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of Citigroup 2010 credit commitments that are U.S.-based using the *augmented* tool set."
    )
    parser.add_argument("--output", required=True, help="Destination file where the answer will be written")
    args = parser.parse_args()

    percentage = compute_us_share_percentage(TARGET_DATE)
    answer = f"{percentage}%"

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
