import argparse

from tools_augmented import (
    compute_absolute_growth,
    get_yoy_variance,
    calculate_percentage,
)


###############################################################################
# correct_plan_augmented.py                                                    #
# --------------------------------------------------------------------------- #
# This script re-implements the reference reasoning chain but now relies on   #
# the *augmented* tool layer living in tools_augmented.py.  Although the task #
# ("What percentage of the growth in net revenue is attributable to the       #
# change in net wholesale revenue?") is identical, the relevant data now      #
# resides in a richer relational schema and must be retrieved via the new     #
# helpers which abstract that complexity away.                                #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage of net-revenue growth coming from the YoY "
            "variance in net wholesale revenue, using the AUGMENTED tool set."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the computed answer will be saved.",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Determine the absolute growth in *net_revenue* between 2009 & 2010
    # ---------------------------------------------------------------------
    total_growth = compute_absolute_growth("2009", "2010", "net_revenue")

    # ---------------------------------------------------------------------
    # 2. Fetch the YoY variance specifically for *net_wholesale_revenue*
    # ---------------------------------------------------------------------
    wholesale_variance = get_yoy_variance("net_wholesale_revenue")

    # ---------------------------------------------------------------------
    # 3. Express that variance as a percentage of the total growth figure
    # ---------------------------------------------------------------------
    percentage_answer = calculate_percentage(wholesale_variance, total_growth, precision=1)

    # Persist result to the requested output path
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(percentage_answer)


if __name__ == "__main__":
    main()
