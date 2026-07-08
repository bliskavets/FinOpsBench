import argparse

from tools_augmented import (
    find_segment_id,
    get_revenue_for_segment_id,
    calculate_percentage,
)


def main(output_path: str):
    """Derive the correct answer using the augmented tool set.

    The solution purposefully follows a multi-hop reasoning chain:

    1. Resolve human-readable *segment codes* ("gfs", "total consolidated revenues")
       into their internal numeric identifiers via `find_segment_id`.
    2. Retrieve the corresponding revenue figures for fiscal-year 2016 by calling
       `get_revenue_for_segment_id` with the numeric IDs obtained in step 1.
    3. Compute what percentage the GFS revenue represents of the total
       consolidated revenue using `calculate_percentage`.
    4. Persist the formatted answer (e.g. "46%") to the file path supplied via
       the `--output` CLI argument so that the grader can read it later on.
    """

    # --- first hop: translate segment codes to IDs --------------------------------
    gfs_id = find_segment_id("gfs")
    total_id = find_segment_id("total consolidated revenues")

    if gfs_id == -1 or total_id == -1:
        raise RuntimeError("Required segment(s) not found in the database")

    # --- second hop: fetch the numeric revenue amounts ----------------------------
    fiscal_year = 2016
    gfs_revenue = get_revenue_for_segment_id(gfs_id, fiscal_year)
    total_revenue = get_revenue_for_segment_id(total_id, fiscal_year)

    # --- final hop: compute the percentage and output -----------------------------
    answer = calculate_percentage(gfs_revenue, total_revenue)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using augmented tools")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    main(args.output)
