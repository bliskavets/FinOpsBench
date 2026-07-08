import argparse
from tools_augmented import (
    list_all_metrics,
    list_available_yoy_pairs,
    get_yoy_change,
    compute_percentage,
)


###############################################################################
#  Correct plan for the AUGMENTED environment                                #
#                                                                             #
#  An explicit, multi-hop chain of calls that an agent could in principle      #
#  discover by itself.  The steps are:                                         #
#                                                                             #
#  1.  Discover which metrics exist ("net_income" is one of them).             #
#  2.  For that metric, list all year-over-year pairs that have a stored       #
#      change.  Identify the two pairs we care about: 2014→2015 and 2015→2016. #
#  3.  Retrieve those two numeric changes via `get_yoy_change`.                #
#  4.  Compute the percentage ratio (rounded) with `compute_percentage`.       #
###############################################################################

def locate_required_pairs(metric: str):
    """Return the YoY changes for 2014→2015 and 2015→2016 for *metric*."""
    pairs = list_available_yoy_pairs(metric)
    delta_14_15 = None
    delta_15_16 = None

    for yr_from, yr_to in pairs:
        if yr_from == 2014 and yr_to == 2015:
            delta_14_15 = get_yoy_change(metric, yr_from, yr_to)
        elif yr_from == 2015 and yr_to == 2016:
            delta_15_16 = get_yoy_change(metric, yr_from, yr_to)

    if delta_14_15 is None or delta_15_16 is None:
        raise ValueError("Could not find both required YoY deltas in DB.")

    return delta_14_15, delta_15_16


def main(output_path: str):
    # Step 1 — discover metrics and pick out "net_income"
    metrics = list_all_metrics()
    if "net_income" not in metrics:
        raise ValueError("'net_income' metric absent from database — data corrupt.")

    # Step 2 & 3 — locate and fetch the two YoY changes we need
    delta_14_15, delta_15_16 = locate_required_pairs("net_income")

    # Step 4 — compute the requested percentage (2015 increase as % of 2016)
    answer = compute_percentage(delta_14_15, delta_15_16)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
