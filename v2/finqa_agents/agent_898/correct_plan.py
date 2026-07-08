import argparse

from tools import (
    get_segment_revenue,
    get_total_consolidated_revenue,
    calculate_percentage,
)

"""
correct_plan.py
----------------
This script encodes the reference (ground-truth) solution path for the task
"What percentage of total consolidated revenues was GFS segment in 2017?".

The path deliberately mirrors the multi-hop reasoning an agent is expected to
perform using the authorised tools:

  1. Fetch 2017 revenue for the GFS segment.                (tool: get_segment_revenue)
  2. Fetch 2017 total consolidated revenue (all segments). (tool: get_total_consolidated_revenue)
  3. Compute GFS share as a percentage of the total.       (tool: calculate_percentage)

The final answer is written to the file supplied via --output.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain 2017 revenue for the GFS segment (in millions)
    gfs_2017_revenue = get_segment_revenue(2017, "gfs")

    # Step 2 – obtain 2017 total consolidated revenues (in millions)
    total_2017_revenue = get_total_consolidated_revenue(2017)

    # Step 3 – compute the percentage share and convert to the required string format
    answer = calculate_percentage(gfs_2017_revenue, total_2017_revenue)

    # Persist result so the evaluation harness can read it later
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
