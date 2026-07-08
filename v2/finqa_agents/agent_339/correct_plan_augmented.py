import argparse
from pathlib import Path

from tools_augmented import (
    list_available_for_sale_security_categories,
    get_lot_codes_for_category,
    get_lot_acquisition_cost,
    get_lot_latest_fair_value,
)

def compute_total_gain_loss() -> float:
    """Follow a multi-hop path through the augmented tool set to obtain the
    gain/loss if every available-for-sale security were liquidated at its
    current fair value.

    Steps
    -----
    1. Discover *all* AFS categories.
    2. For each category, enumerate its lot codes.
    3. For every lot:
       a. Retrieve acquisition cost.
       b. Retrieve the **latest** fair value.
    4. Aggregate totals and return fair – cost, rounded to one decimal place.
    """
    total_cost = 0.0
    total_fair_value = 0.0

    # Step 1: categories
    afs_categories = list_available_for_sale_security_categories()

    # Step 2–3: traverse down to the lot level
    for category in afs_categories:
        lot_codes = get_lot_codes_for_category(category)
        for lot in lot_codes:
            total_cost += get_lot_acquisition_cost(lot)
            total_fair_value += get_lot_latest_fair_value(lot)

    gain_loss = total_fair_value - total_cost
    return round(gain_loss, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute gain/loss using augmented tools")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_total_gain_loss()
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
