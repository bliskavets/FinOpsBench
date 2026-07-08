import argparse
from tools_augmented import (
    list_years_with_fuel_stats,
    get_fuel_expense_millions,
    get_fuel_share_percentage,
    compute_total_operating_expenses,
    list_operating_expense_components,  # not strictly needed but we will use it for an integrity check
)


def main(output_path: str):
    """Derive total operating expenses for the year 2017 using *augmented* tools.

    The plan purposely performs multiple hops and an integrity cross-check so
    that the solution is transparent and demonstrates how the exposed helper
    functions can be chained together.
    """

    # ------------------------------------------------------------------
    # 1) Discover what years are available (exploration / first hop)
    # ------------------------------------------------------------------
    available_years = list_years_with_fuel_stats()
    if 2017 not in available_years:
        raise ValueError("Year 2017 missing from augmented DB — cannot solve task.")

    # ------------------------------------------------------------------
    # 2) Retrieve the *two* key figures for the target year (second hop)
    # ------------------------------------------------------------------
    fuel_expense_2017 = get_fuel_expense_millions(2017)     # USD millions
    fuel_share_pct_2017 = get_fuel_share_percentage(2017)   # percentage

    # ------------------------------------------------------------------
    # 3) Compute total operating expenses from the inputs (third hop)
    # ------------------------------------------------------------------
    total_opex_2017 = compute_total_operating_expenses(
        fuel_expense_mil=fuel_expense_2017,
        fuel_share_pct=fuel_share_pct_2017,
    )

    # Round to the nearest whole million to mirror financial statement style
    total_opex_rounded = int(round(total_opex_2017))

    # ------------------------------------------------------------------
    # 4) OPTIONAL integrity cross-check: verify that the component breakdown
    #    stored in the DB sums (approximately) to the derived total.  This is
    #    not required for the answer but shows another possible hop that an
    #    agent could attempt.  We tolerate ±1 because of rounding in synthetic
    #    generation.
    # ------------------------------------------------------------------
    try:
        components = list_operating_expense_components(2017)
        component_sum = sum(v for _, v in components)
        if abs(component_sum - total_opex_rounded) > 1:
            # Should not happen but we warn for visibility; keep answer anyway.
            print(
                f"[warning] Component breakdown (≈{component_sum}) does not match derived opex ({total_opex_rounded})."
            )
    except Exception:
        # If for some reason the table lookup fails we proceed; it is optional.
        pass

    # ------------------------------------------------------------------
    # 5) Write final answer
    # ------------------------------------------------------------------
    answer = f"{total_opex_rounded}\n"  # newline important for evaluator
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the aircraft-fuel task using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
