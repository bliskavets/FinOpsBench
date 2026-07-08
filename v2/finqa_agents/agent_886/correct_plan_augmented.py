import argparse
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    get_annual_expense,
    compute_simple_average,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average CAPEX for 2016 and 2015 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step-1  —  Discover the correct category identifier for CAPEX.
    # ---------------------------------------------------------------------
    available_cats = list_expense_categories()
    if "CAPEX" not in available_cats:
        raise RuntimeError("CAPEX category not found in the database – cannot continue.")

    # (Even though get_annual_expense accepts the *name*, we purposefully go
    # through get_category_id to demonstrate an extra hop.)
    capex_cat_id = get_category_id("CAPEX")
    # Note: get_category_id returns the ID, but get_annual_expense expects the
    # *name*.  We will still use the name for the subsequent call.  The detour
    # through the ID is intentional to illustrate a multi-hop plan.

    # ---------------------------------------------------------------------
    # Step-2  —  Fetch annual CAPEX for each target year.
    # ---------------------------------------------------------------------
    target_years = [2016, 2015]
    annual_values = []
    for yr in target_years:
        capex_amount = get_annual_expense(yr, "CAPEX")
        annual_values.append(capex_amount)

    # ---------------------------------------------------------------------
    # Step-3  —  Compute the integer average (millions).
    # ---------------------------------------------------------------------
    avg_capex = compute_simple_average(annual_values)

    # ---------------------------------------------------------------------
    # Step-4  —  Persist the answer.
    # ---------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(str(avg_capex))


if __name__ == "__main__":
    main()
