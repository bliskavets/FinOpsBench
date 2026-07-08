import argparse

from tools import (
    get_cash_flow_hedge_fair_value,
    list_years_with_fair_value,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in the estimated fair value of the company's cash-flow hedges from 2005 to 2006 using provided tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to a file where the answer string will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1) Discover which years are present in the database so that the code
    #    stays data-driven (does not hard-code 2005 & 2006).
    # ---------------------------------------------------------------------
    years = list_years_with_fair_value()
    if len(years) < 2:
        raise RuntimeError(
            "Need at least two years of fair-value data to compute a percentage change."
        )

    # We assume we want the change from the earlier year to the later year.
    old_year, new_year = years[0], years[-1]  # years are already sorted

    # ---------------------------------------------------------------------
    # 2) Fetch the fair-value numbers for those two years.
    # ---------------------------------------------------------------------
    old_value = get_cash_flow_hedge_fair_value(old_year)
    new_value = get_cash_flow_hedge_fair_value(new_year)

    # ---------------------------------------------------------------------
    # 3) Calculate the percentage change using the dedicated helper.
    # ---------------------------------------------------------------------
    answer = calculate_percentage_change(old_value, new_value, decimals=1)

    # ---------------------------------------------------------------------
    # 4) Persist the result.
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
