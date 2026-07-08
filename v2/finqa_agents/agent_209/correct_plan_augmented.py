import argparse

from tools_augmented import (
    get_expense_amount,
    get_share_positions,
    convert_shares,
    usd_per_share,
)

REPORT_DATE = "2009-12-31"
AWARD_NAME = "performance_retention"


def select_relevant_share_position(positions):
    """Pick the share-position row that represents the total shares outstanding.

    The augmented DB can contain multiple rows for the same award/date expressed in
    different magnitude units ("units", "thousand", "million").  All of them are
    numerically equivalent once converted, but to keep the procedure generic we:

    1. Convert every row to *units* using ``convert_shares``.
    2. Return the first non-zero value (any will do because they are equivalent).
    """
    for row in positions:
        units = convert_shares(row["shares"], row["unit"], "units")
        if units > 0:
            return units
    raise ValueError("No valid share position found (all zero).")


def main():
    parser = argparse.ArgumentParser(description="Compute remaining compensation expense per share using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    # Step 1 – fetch total un-recognised compensation (USD)
    total_unrec_usd = get_expense_amount(AWARD_NAME, REPORT_DATE, expense_type="unrecognised")

    # Step 2 – gather *all* share positions for the same award/date
    share_positions = get_share_positions(AWARD_NAME, REPORT_DATE)

    # Step 3 – select a suitable row and convert it to individual share units
    total_shares_units = select_relevant_share_position(share_positions)

    # Step 4 – compute the per-share amount
    per_share = usd_per_share(total_unrec_usd, total_shares_units)

    answer = f"{per_share:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
