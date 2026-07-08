import argparse

from tools_augmented import (
    list_all_plans,
    find_plan_id,
    list_periods_for_plan,
    get_period_id,
    get_payment_amount,
    calculate_ratio,
)

# Constants describing the target of our calculation
TARGET_PLAN_NAME = "qualified defined benefit pension plans"
START_PERIOD_LABEL = "2019"
FUTURE_PERIOD_LABEL = "2024-2028"


def main():
    """Follow a multi-step tool-based plan to compute the desired ratio."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1) Explore all plans (demonstrates discovery capability, not strictly needed later)
    _ = list_all_plans()

    # 2) Resolve the numeric ID for the target plan
    plan_id = find_plan_id(TARGET_PLAN_NAME)

    # 3) Inspect available periods for that plan (again, mostly for demonstration)
    _ = list_periods_for_plan(plan_id)

    # 4) Translate the human readable period labels into internal IDs
    start_period_id = get_period_id(START_PERIOD_LABEL)
    future_period_id = get_period_id(FUTURE_PERIOD_LABEL)

    # 5) Retrieve the payment amounts (in millions USD) for both periods
    amount_start = get_payment_amount(plan_id, start_period_id)      # 2019 amount
    amount_future = get_payment_amount(plan_id, future_period_id)    # 2024-2028 aggregate amount

    # 6) Compute the required ratio and round to two decimals
    ratio = calculate_ratio(amount_future, amount_start, round_to=2)

    # 7) Persist the answer so that the evaluation harness can read it
    with open(args.output, "w") as fh:
        fh.write(str(ratio))


if __name__ == "__main__":
    main()
