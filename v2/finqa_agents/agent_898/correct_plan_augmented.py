import argparse

from tools_augmented import (
    resolve_segment_alias,
    fetch_revenue,
    fetch_total_revenue,
    compute_percentage,
)

"""
correct_plan_augmented.py
--------------------------------
Ground-truth solution path for the augmented synthetic environment.

Question
    What percentage of total consolidated revenues was GFS segment in 2017?

Planned tool path
    1. resolve_segment_alias  – map "gfs" to its internal segment_id.
    2. fetch_revenue          – obtain the 2017 revenue (mn) for that segment.
    3. fetch_total_revenue    – obtain the 2017 consolidated revenue (mn).
    4. compute_percentage     – compute and format the share as a percentage.

The final answer is persisted to the location provided via --output so the
evaluation harness can later compare the agent’s response to this ground truth.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File in which the computed answer will be stored"
    )
    args = parser.parse_args()

    # Step 1 – resolve the human alias "gfs" into the DB primary key
    gfs_id: int = resolve_segment_alias("gfs")

    # Step 2 – fetch the 2017 revenue for the GFS segment (in millions)
    gfs_2017_revenue: float = fetch_revenue(gfs_id, 2017)

    # Step 3 – fetch the 2017 total consolidated revenue (in millions)
    total_2017_revenue: float = fetch_total_revenue(2017)

    # Step 4 – compute GFS share as a percentage of the total
    answer: str = compute_percentage(gfs_2017_revenue, total_2017_revenue)

    # Persist the outcome so downstream checks can read it
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
