import argparse
from tools import (
    get_weighted_average_coupon,
    get_effective_average_borrowing_rate_after_swaps,
    compute_difference,
)


def main():
    """Derive the required answer for the question by orchestrating the provided tools.

    Question (for reference):
        What was the effect in difference of average borrowing rate due to the use of swaps in 2012?

    Strategy:
        1. Fetch the weighted-average coupon for 2012.
        2. Fetch the effective average borrowing rate after swaps for 2012.
        3. Compute their difference (coupon – effective) rounded to one decimal place.
        4. Emit the result with a percent sign, e.g. "2.1%".
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    year = 2012

    # Step 1 & 2: obtain both rates from the database via tools
    coupon_rate = get_weighted_average_coupon(year)
    effective_rate = get_effective_average_borrowing_rate_after_swaps(year)

    # Step 3: compute the difference
    difference = compute_difference(coupon_rate, effective_rate)

    # Step 4: format and write
    answer = f"{difference}%"  # keep one-decimal precision followed by percent sign
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
