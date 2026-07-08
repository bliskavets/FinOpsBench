import argparse

from tools_augmented import (
    list_active_plans,
    get_assumption_value_for_year,
    calculate_percentage_change,
    format_percentage,
)

def get_pension_plan_id() -> int:
    """Locate the plan_id for the active pension plan by inspecting the list of plans.

    We purposefully obtain the id indirectly (via list_active_plans) instead of
    calling the more direct helper in order to emphasise a multi-step reasoning
    path that an agent could also follow.
    """
    active_plans = list_active_plans()
    for plan in active_plans:
        if plan["plan_type"] == "pension":
            return plan["plan_id"]
    # If no pension plan is found something is terribly wrong
    raise RuntimeError("Active pension plan not found in database.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – identify the relevant plan
    # ------------------------------------------------------------------
    pension_plan_id = get_pension_plan_id()

    # ------------------------------------------------------------------
    # Step 2 – retrieve the weighted-average discount rates for 2010 & 2011
    # ------------------------------------------------------------------
    rate_2011 = get_assumption_value_for_year(pension_plan_id, "discount_rate", 2011)
    rate_2010 = get_assumption_value_for_year(pension_plan_id, "discount_rate", 2010)

    # ------------------------------------------------------------------
    # Step 3 – compute percentage change and format nicely
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(rate_2011, rate_2010)
    answer = format_percentage(pct_change, decimals=1)

    # ------------------------------------------------------------------
    # Step 4 – output so that the grader can compare
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
