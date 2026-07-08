import argparse

from tools import (
    get_total_fair_value_of_all_common_units_millions,
    get_book_value_of_properties_and_equipment_millions,
    get_total_number_of_common_units,
)

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script reproduces, step-by-step, the reasoning required to answer the
# question:
#   "According to line 1, how much is each individual HEP common unit worth?"
#
# The logic is exactly the same as in the analyst’s manual solution, but all
# raw figures are obtained *exclusively* through the high-level tools exposed
# in tools.py so that no direct SQL is ever executed here.
# -----------------------------------------------------------------------------


def compute_per_unit_value() -> float:
    """Return the per-unit value in USD, rounded to two decimals."""
    # Step 1: obtain the aggregate (fair) value attributed to all units (in MM$)
    fair_value_m = get_total_fair_value_of_all_common_units_millions()

    # Step 2: obtain the portion of that value that is attributable to
    #          properties & equipment, also expressed in MM$
    props_equipment_m = get_book_value_of_properties_and_equipment_millions()

    # Step 3: obtain the exact count of outstanding HEP common units
    total_units = get_total_number_of_common_units()

    # Step 4: compute the net value allocated to the equity units (USD)
    net_value_usd = (fair_value_m - props_equipment_m) * 1_000_000  # convert MM$

    # Step 5: derive the per-unit figure and round to two decimals
    per_unit_usd = round(net_value_usd / total_units, 2)

    return per_unit_usd


def main():
    parser = argparse.ArgumentParser(description="Compute per-unit value of HEP common units.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_per_unit_value()

    # Persist the answer for the evaluator
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()
