import argparse
from tools_augmented import (
    get_segments_under_business_group,
    get_reported_revenue,
    sum_amounts,
    get_adjustments,
    subtract,
)


def compute_tss_2003_excluding_special_gain() -> int:
    """Return 2003 Total Treasury & Securities Services revenue net of 1-off gain."""

    # ------------------------------------------------------------------
    # 1. Identify the component segments that roll-up to the business
    # ------------------------------------------------------------------
    segments = get_segments_under_business_group("Total Treasury & Securities Services")
    if not segments:
        raise ValueError("Business group mapping returned no segments – cannot proceed.")

    # ------------------------------------------------------------------
    # 2. Pull the *reported* revenue for each constituent segment and total
    # ------------------------------------------------------------------
    reported_amounts = []
    for seg in segments:
        amt = get_reported_revenue(2003, seg)
        if amt is None:
            raise ValueError(f"Missing 2003 revenue for segment: {seg}")
        reported_amounts.append(amt)

    total_reported = sum_amounts(reported_amounts)

    # ------------------------------------------------------------------
    # 3. Retrieve *special_gain* adjustments for 2003 and aggregate them
    # ------------------------------------------------------------------
    special_gains_rows = get_adjustments(2003, adjustment_type="special_gain")
    gain_amounts = [row[2] for row in special_gains_rows]  # (segment_or_None, desc, amount)
    total_special_gains = sum_amounts(gain_amounts)

    # ------------------------------------------------------------------
    # 4. Subtract gains from reported revenue to obtain the underlying figure
    # ------------------------------------------------------------------
    adjusted_revenue = subtract(total_reported, total_special_gains)
    return adjusted_revenue


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    answer = compute_tss_2003_excluding_special_gain()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()