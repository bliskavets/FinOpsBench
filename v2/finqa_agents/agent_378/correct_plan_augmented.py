import argparse

from tools_augmented import (
    get_metric_id,
    get_metric_value_by_id,
    get_rate_adjustment,
)

def compute_borrowing_rate_difference(year: int) -> str:
    """Compute the reduction in Morgan Stanley's borrowing cost that is
    attributable to swaps for a given *year*.

    Steps (multi-hop):
    1. Look-up the *metric_id* for the base coupon rate.
    2. Retrieve the coupon's numeric value for *year*.
    3. Fetch the specific *rate_reduction_swaps* adjustment stored as a delta.
    4. Derive the effective rate *after swaps* by adding the adjustment to the
       coupon (adjustments are signed; for 2015 it is −1.9).
    5. Calculate the difference between coupon and effective rate and format it
       as a percentage string with one decimal place.
    """
    # 1️⃣  Base metric identifier
    coupon_metric_id = get_metric_id("coupon")

    # 2️⃣  Base coupon value
    coupon_rate = get_metric_value_by_id(coupon_metric_id, year)

    # 3️⃣  Swap-related adjustment (negative value → rate reduction)
    swap_adjustment = get_rate_adjustment(year, "rate_reduction_swaps")

    # 4️⃣  Effective borrowing rate after swaps
    effective_rate = coupon_rate + swap_adjustment

    # 5️⃣  Difference attributable to swaps
    diff = coupon_rate - effective_rate
    return f"{diff:.1f}%"


def main(output_path: str):
    answer = compute_borrowing_rate_difference(2015)

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute Morgan Stanley's borrowing-rate reduction due to swaps for 2015."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
