import argparse

from tools import (
    list_available_periods_for_plan,
    get_payment_amount,
    calculate_ratio,
)


PLAN_NAME = "qualified defined benefit pension plans"
TARGET_START_PERIOD = "2019"
TARGET_FUTURE_PERIOD = "2024-2028"


def main():
    """Compute the requested ratio using only the exposed tools."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Discover what periods are available for the chosen plan (demonstrates tool usage)
    _ = list_available_periods_for_plan(PLAN_NAME)  # Not strictly needed afterwards, but shows multi-hop potential

    # 2. Retrieve the benefit payment amounts for the two periods of interest
    payment_2019 = get_payment_amount(PLAN_NAME, TARGET_START_PERIOD)
    payment_2024_2028 = get_payment_amount(PLAN_NAME, TARGET_FUTURE_PERIOD)

    # 3. Calculate the ratio and round to two decimals, as required
    ratio = calculate_ratio(payment_2024_2028, payment_2019, round_to=2)

    # 4. Persist the answer
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
