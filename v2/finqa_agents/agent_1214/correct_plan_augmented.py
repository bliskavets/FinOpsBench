import argparse
from tools_augmented import (
    list_all_plan_names,
    get_activity_ids_by_plan_and_type,
    get_units_string_by_activity_id,
    get_fair_value_string_by_activity_id,
    parse_absolute_thousand_units,
    parse_fair_value_as_float,
    compute_total_value,
    format_to_two_decimals,
)


def select_latest_activity_id(plan_name: str, activity_type: str) -> int:
    """Return the *most recent* activity_id for a given plan & type.

    We rely on the disclosure_year field to decide recency (higher ⇒ newer).
    """
    activities = get_activity_ids_by_plan_and_type(plan_name, activity_type)
    if not activities:
        raise ValueError(f"No '{activity_type}' activities found for plan '{plan_name}'.")

    # activities are already sorted DESC by year in the helper, so take first
    return activities[0]["activity_id"]


def main():
    parser = argparse.ArgumentParser(description="Compute total value of forfeited units (augmented path)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step-1: Identify the correct plan from the roster of plans
    target_plan = "Deferred Stock Unit Plan"  # derived from scenario narrative
    if target_plan not in list_all_plan_names():
        raise RuntimeError("Target plan missing from database; setup error.")

    # Step-2: Among that plan's forfeiture events, pick the latest year (2013)
    activity_id = select_latest_activity_id(target_plan, "forfeited")

    # Step-3: Retrieve raw disclosure strings for units & fair-value
    units_str = get_units_string_by_activity_id(activity_id)
    fv_str = get_fair_value_string_by_activity_id(activity_id)

    # Step-4: Parse numerics
    units_thousands = parse_absolute_thousand_units(units_str)
    fair_value = parse_fair_value_as_float(fv_str)

    # Step-5: Monetary total (still in thousands)
    total_value = compute_total_value(units_thousands, fair_value)

    # Step-6: Format to 2-decimal precision
    answer = format_to_two_decimals(total_value)

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()