import argparse
from tools_augmented import (
    find_repurchase_period_ids_overlapping_month,
    get_repurchase_summary,
    calculate_value_in_millions,
)

def main(output_path: str):
    """Derive the total value (in millions) of shares repurchased during
    December-2012 using ONLY the augmented tool-suite.

    The logic intentionally forces multiple hops:
      1. Discover the repurchase-period IDs that overlap the target month.
      2. Fetch the numeric disclosure for every period.
      3. Convert each block (shares × price) into a dollar value (mn).
      4. Aggregate and round to the single-decimal format used in filings.
    """

    # 1) Identify all period IDs overlapping December 2012
    dec_ids = find_repurchase_period_ids_overlapping_month(2012, 12)

    # 2 & 3) Pull each summary and translate into value (mn)
    block_values = []
    for pid in dec_ids:
        summary = get_repurchase_summary(pid)
        val_mn = calculate_value_in_millions(
            summary["shares_purchased"], summary["average_price_per_share"], rounding=3
        )
        block_values.append(val_mn)

    # 4) Aggregate and final round to 1-dp
    total_value_mn = round(sum(block_values), 1)

    with open(output_path, "w") as f:
        f.write(str(total_value_mn))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the computed answer")
    args = parser.parse_args()
    main(args.output)
