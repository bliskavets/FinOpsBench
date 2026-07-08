import argparse

from tools import (
    calculate_inventory_change,
    cfo_effect_from_inventory_change,
)


def compute_answer():
    """Compute the CFO impact of the 2016 change in Inventories at LIFO (net).

    Steps of the plan (all values are in thousands of USD):
        1. Obtain the 2015 and 2016 year-end balances for Inventories at LIFO – Net
           using the helper tool ``calculate_inventory_change`` which internally
           leverages ``get_inventory_balance``.
        2. Convert that inventory change into its cash-flow effect with
           ``cfo_effect_from_inventory_change``: an inventory *increase* is a
           *use* of cash and therefore reduces CFO (negative sign).
    """
    # 1. Change in inventory between FY-2015 and FY-2016 (positive => increase)
    change_thousands = calculate_inventory_change(
        start_year=2015, end_year=2016, valuation_method="LIFO"
    )

    # 2. Translate inventory change into CFO impact
    cfo_effect_thousands = cfo_effect_from_inventory_change(change_thousands)
    return cfo_effect_thousands  # expected: -151100



def main():
    parser = argparse.ArgumentParser(
        description="Compute CFO effect from 2016 LIFO inventory change"
    )
    parser.add_argument("--output", required=True, help="Output file path for answer")
    args = parser.parse_args()

    answer = compute_answer()

    # Write answer as a plain string (may be negative) to the specified file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
