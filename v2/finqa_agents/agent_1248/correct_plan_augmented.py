import argparse

from tools_augmented import (
    get_reports_for_year,
    get_weighted_average_coupon,
    get_effective_avg_after_swaps,
    compute_difference,
)


def main():
    """Derive the required answer for the question using the augmented toolset.

    Question (for reference only):
        What was the effect in difference of average borrowing rate due to the use of swaps in 2012?

    High-level recipe with augmented tools:
        1. Locate the *consolidated* financial report for fiscal-year 2012.
        2. Extract the weighted-average coupon and the effective average rate *after* swaps.
        3. Compute the positive difference (coupon – effective) rounded to one decimal place.
        4. Emit the answer as a percentage string, e.g. "2.1%".
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    year = 2012

    # ------------------------------------------------------------------
    # Step 1 – identify the correct consolidated report for 2012
    # ------------------------------------------------------------------
    consolidated_reports = get_reports_for_year(year, consolidated_only=True)
    if not consolidated_reports:
        raise RuntimeError(f"No consolidated report found for year {year} – cannot proceed")

    # There should be only one consolidated report for Morgan Stanley in our
    # synthetic DB, but we pick the first defensively.
    report_id = consolidated_reports[0]["id"]

    # ------------------------------------------------------------------
    # Step 2 – fetch the two relevant metrics via the helper wrappers
    # ------------------------------------------------------------------
    coupon_rate = get_weighted_average_coupon(report_id)
    effective_rate = get_effective_avg_after_swaps(report_id)

    # ------------------------------------------------------------------
    # Step 3 – compute the difference (impact of swaps)
    # ------------------------------------------------------------------
    difference = compute_difference(coupon_rate, effective_rate)

    # ------------------------------------------------------------------
    # Step 4 – format & persist
    # ------------------------------------------------------------------
    answer = f"{difference}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
