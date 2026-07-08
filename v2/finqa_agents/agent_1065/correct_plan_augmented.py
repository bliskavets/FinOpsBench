import argparse
from tools_augmented import (
    list_active_plans_by_scope,
    get_expected_return_range_for_plan,
    compute_min_low_max_high,
    compute_average_rate,
)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the overall average of the minimum low-rate and maximum "
            "high-rate expected returns for all active international pension "
            "plans in fiscal 2013."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover all active international plans
    # ------------------------------------------------------------------
    plans = list_active_plans_by_scope("International")
    if not plans:
        raise RuntimeError("No active international plans found – cannot proceed.")

    # ------------------------------------------------------------------
    # 2. Gather expected return ranges for fiscal year 2013
    # ------------------------------------------------------------------
    ranges = []
    for plan_id, _ in plans:
        try:
            rng = get_expected_return_range_for_plan(plan_id, 2013)
            ranges.append(rng)
        except ValueError:
            # Some plans might not have data for 2013; just skip them.
            continue

    if not ranges:
        raise RuntimeError("No expected return data for international plans in 2013.")

    # ------------------------------------------------------------------
    # 3. Collapse to a single (min_low, max_high) pair across all plans
    # ------------------------------------------------------------------
    min_low, max_high = compute_min_low_max_high(ranges)

    # ------------------------------------------------------------------
    # 4. Compute the arithmetic mean and format it with a percent sign
    # ------------------------------------------------------------------
    answer = compute_average_rate(min_low, max_high)

    # ------------------------------------------------------------------
    # 5. Persist the answer for evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
