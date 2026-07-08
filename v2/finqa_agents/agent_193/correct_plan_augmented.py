import argparse
from tools_augmented import (
    get_capital_plan_id,
    get_category_id_by_name,
    get_allocation_amount,
    convert_to_millions,
)


def compute_percentage(numerator_mil: float, denominator_mil: float) -> float:
    """Return share of numerator over denominator as a percentage, rounded to 1-dp."""
    pct = (numerator_mil / denominator_mil) * 100.0
    return round(pct, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of 2015 capital plan allocated to PTC using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve internal identifiers (plan & categories)
    # ------------------------------------------------------------------
    plan_2015_id = get_capital_plan_id(2015)
    cat_total_id = get_category_id_by_name("total")
    cat_ptc_id = get_category_id_by_name("ptc")

    # ------------------------------------------------------------------
    # 2. Fetch monetary amounts + their units for both allocations
    # ------------------------------------------------------------------
    total_amt, total_unit = get_allocation_amount(plan_2015_id, cat_total_id)
    ptc_amt, ptc_unit = get_allocation_amount(plan_2015_id, cat_ptc_id)

    # ------------------------------------------------------------------
    # 3. Normalise everything to a common unit (millions of dollars)
    # ------------------------------------------------------------------
    total_mil = convert_to_millions(total_amt, total_unit)
    ptc_mil = convert_to_millions(ptc_amt, ptc_unit)

    # ------------------------------------------------------------------
    # 4. Compute the requested percentage & format answer
    # ------------------------------------------------------------------
    percentage = compute_percentage(ptc_mil, total_mil)
    answer = f"{percentage}%"

    # ------------------------------------------------------------------
    # 5. Persist result
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
