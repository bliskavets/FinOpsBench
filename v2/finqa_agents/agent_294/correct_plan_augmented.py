import argparse

from tools_augmented import (
    get_period_id_for_year,
    get_inventory_amount,
    calculate_difference,
    cfo_effect_from_inventory_change,
)


def compute_cfo_effect_for_inventory_change(
    start_fiscal_year: int, end_fiscal_year: int, valuation_method: str = "LIFO"
) -> int:
    """High-level routine that follows these discrete hops (mirroring what an
    agent must eventually do with the exposed tools):

    1. Translate each fiscal year into its internal fiscal-period id
       (get_period_id_for_year).
    2. Pull the *net* inventory amount for the chosen valuation method for
       each period (get_inventory_amount).
    3. Compute the numerical change, end minus start (calculate_difference).
    4. Convert that working-capital change into its Cash-Flow-from-Operations
       effect (cfo_effect_from_inventory_change).  By convention, an increase
       in inventory is a *use* of cash, hence a negative CFO impact.
    """

    # 1. Resolve period identifiers
    start_period_id = get_period_id_for_year(start_fiscal_year)
    end_period_id = get_period_id_for_year(end_fiscal_year)

    # 2. Retrieve inventory balances (already in THOUSANDS of USD)
    start_inv = get_inventory_amount(start_period_id, valuation_method, gross_or_net="NET")
    end_inv = get_inventory_amount(end_period_id, valuation_method, gross_or_net="NET")

    # 3. Determine the change (positive = increase)
    change_thousands = calculate_difference(start_inv, end_inv)

    # 4. Translate to CFO impact
    cfo_effect_thousands = cfo_effect_from_inventory_change(change_thousands)
    return cfo_effect_thousands


def main():
    parser = argparse.ArgumentParser(
        description="Compute CFO impact from the 2016 change in LIFO net inventory (augmented plan)"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # Compute the answer for FY-2016 versus FY-2015
    answer_value = compute_cfo_effect_for_inventory_change(2015, 2016, valuation_method="LIFO")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()
