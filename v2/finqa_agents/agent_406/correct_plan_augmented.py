import argparse

from tools_augmented import (
    list_hedge_ids_by_designation,
    list_years_with_valuations,
    aggregate_hedge_values,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in the aggregated estimated fair "
            "value of the company's CASH-FLOW hedges from 2005 to 2006 using "
            "only the high-level tools exposed in tools_augmented.py."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify all ACTIVE cash-flow hedges.
    # ------------------------------------------------------------------
    cash_flow_hedge_ids = list_hedge_ids_by_designation("cash_flow", active_only=True)
    if not cash_flow_hedge_ids:
        raise RuntimeError("No active cash-flow hedges found in the database.")

    # ------------------------------------------------------------------
    # 2) Verify that both 2005 and 2006 valuations exist for AT LEAST one of
    #    those hedges. This keeps the code data-driven and guards against
    #    schema/data changes.
    # ------------------------------------------------------------------
    available_years = set(list_years_with_valuations(cash_flow_hedge_ids))
    if not {2005, 2006}.issubset(available_years):
        raise RuntimeError("Valuations for 2005 and 2006 are required but not both present.")

    # ------------------------------------------------------------------
    # 3) Aggregate fair-value numbers across all relevant hedges for each year.
    # ------------------------------------------------------------------
    fv_2005 = aggregate_hedge_values(cash_flow_hedge_ids, 2005)
    fv_2006 = aggregate_hedge_values(cash_flow_hedge_ids, 2006)

    # ------------------------------------------------------------------
    # 4) Compute the percentage change (2005 → 2006).
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(fv_2005, fv_2006, decimals=1)

    # ------------------------------------------------------------------
    # 5) Persist result.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
