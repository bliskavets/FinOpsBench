import argparse
from pathlib import Path
from tools import (
    get_segment_revenue_for_year,
    get_segment_share_percentage,
)

# --------------------------------------------------------------------------- #
# correct_plan.py                                                              #
# --------------------------------------------------------------------------- #
# Computes the correct answer to the question                                  #
#                                                                              #
#   "If HR Solutions generated 25% of total revenues, what were total          #
#    revenues for Aon in 2010 (in millions)?"                                  #
#                                                                              #
# The script demonstrates the sequence of calls an agent could perform using   #
# the public tools exposed in tools.py.                                        #
# --------------------------------------------------------------------------- #

SEGMENT = "HR Solutions"
YEAR = 2010


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # Step 1: fetch the segment revenue for 2010
    revenue_m = get_segment_revenue_for_year(YEAR, SEGMENT)
    if revenue_m is None:
        raise RuntimeError("Revenue not found in DB – database might be missing expected row.")

    # Step 2: fetch the share percentage the segment represents
    share_pct = get_segment_share_percentage(YEAR, SEGMENT)
    if share_pct is None:
        raise RuntimeError("Share percentage not found in DB – database might be missing expected row.")

    # Step 3: compute total consolidated revenue
    total_revenue = revenue_m / (share_pct / 100.0)

    # The reference answer is expected with one decimal place (e.g. 8444.0)
    answer_str = f"{total_revenue:.1f}"

    # Write result
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()