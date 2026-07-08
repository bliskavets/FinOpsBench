import argparse
from tools import (
    get_revenue_segments,
    get_special_gains,
    sum_amounts,
    subtract,
)


def compute_adjusted_tss_2003() -> int:
    """Compute 2003 Total Treasury & Securities Services revenue excluding special gain."""

    # Step 1: pull all revenue segments for 2003
    segments_2003 = get_revenue_segments(2003)

    # Locate the Total Treasury & Securities Services figure
    tss_total = None
    for seg_name, amount in segments_2003:
        if "total treasury" in seg_name.lower():
            tss_total = amount
            break

    if tss_total is None:
        raise ValueError("Total Treasury & Securities Services revenue for 2003 not found in DB.")

    # Step 2: pull all special gains for 2003
    gains_2003 = get_special_gains(2003)

    # Extract just the integer amounts and sum them (there might be more than one)
    gain_amounts = [g[1] for g in gains_2003]
    total_special_gains = sum_amounts(gain_amounts)

    # Step 3: subtract special gains from reported revenue
    adjusted_revenue = subtract(tss_total, total_special_gains)
    return adjusted_revenue


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = compute_adjusted_tss_2003()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
