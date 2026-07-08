import argparse
from tools_augmented import (
    list_nonzero_buckets_for_plan,
    get_shares_for_plan_and_bucket,
    get_bucket_numeric_year,
)


def calculate_percentage_after_2021(plan: str = "PlanA") -> str:
    """Return the percentage of restricted shares for *plan* that will vest **after 2021**.

    The calculation is performed in a multi-step manner using only the high-level
    tools exposed in *tools_augmented.py* (no direct SQL access).
    """

    # 1. Retrieve every bucket with non-zero shares for the selected plan.
    buckets = list_nonzero_buckets_for_plan(plan)
    if not buckets:
        raise ValueError(f"No vesting data found for plan '{plan}'.")

    total_shares = 0
    shares_after_2021 = 0

    # 2. Iterate through each bucket, summing totals and identifying those that
    #    occur strictly after calendar year 2021.
    for bucket in buckets:
        shares = get_shares_for_plan_and_bucket(plan, bucket)
        total_shares += shares

        numeric_year = get_bucket_numeric_year(bucket)
        if numeric_year > 2021:
            shares_after_2021 += shares

    if total_shares == 0:
        raise ValueError("Computed total outstanding shares equals zero – cannot divide by zero.")

    # 3. Compute the percentage and round to the nearest whole number, matching
    #    the convention of the disclosure.
    percentage = round((shares_after_2021 / total_shares) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of restricted shares vesting after 2021 (augmented DB).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_percentage_after_2021()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
