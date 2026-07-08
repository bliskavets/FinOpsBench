import argparse

# ---------------------------------------------------------------------------
# correct_plan.py  (Step 4)
# ---------------------------------------------------------------------------
# This script demonstrates the "ideal" reasoning chain an agent should
# ultimately discover by using the tools defined in tools.py.  It is *not*
# executed by an agent – it is simply the ground-truth reference solution
# that will be used for automated grading.
# ---------------------------------------------------------------------------
# The plan in words:
#   1. Obtain the total net IPO proceeds (in billions)            -> tool A
#   2. Obtain the March-2008 redemption amount (in billions)      -> tool B
#   3. Convert the two raw figures into a percentage string       -> tool C
# ---------------------------------------------------------------------------

from tools import (
    get_net_ipo_proceeds_billion,
    get_march_2008_redemption_b_c_series_i_billion,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # Step 1: fetch the overall IPO proceeds
    net_ipo_bil = get_net_ipo_proceeds_billion()

    # Step 2: fetch the redemption cash outflow for March-2008 (class B & C-I)
    redemption_bil = get_march_2008_redemption_b_c_series_i_billion()

    # Step 3: transform the numbers into a human-readable percentage
    answer = calculate_percentage(part=redemption_bil, whole=net_ipo_bil)

    # Persist the answer so that the test harness can pick it up
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
