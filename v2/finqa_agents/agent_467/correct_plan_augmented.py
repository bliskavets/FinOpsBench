import argparse
from tools_augmented import (
    get_asset_class_id,
    get_plan_type_id,
    get_plan_year_id,
    get_permitted_range,
    calculate_percentage_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Execute the canonical multi-hop plan on the augmented DB to derive the final answer.")
    parser.add_argument("--output", required=True, help="File path where the answer string should be written.")
    args = parser.parse_args()

    # Step 1: resolve identifiers we need to navigate the relational schema
    asset_class_id = get_asset_class_id("U.S. Equities")
    plan_type_id = get_plan_type_id("Master Trust")
    plan_year_id = get_plan_year_id(plan_type_id, 2018)  # fiscal year of interest

    # Step 2: retrieve the permitted range for that asset class & year
    min_percent, max_percent = get_permitted_range(asset_class_id, plan_year_id)

    # Step 3: compute the percentage-point spread
    difference = calculate_percentage_difference(min_percent, max_percent)

    # Step 4: format per original question expectations
    answer = f"{difference}%"

    # Persist result so the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
