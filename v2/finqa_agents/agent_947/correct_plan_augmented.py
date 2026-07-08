import argparse
from pathlib import Path

# Bring in the augmented tool-layer -----------------------------------------
from tools_augmented import (
    get_segment_id_by_name,
    get_financial_metric_value,
    get_share_snapshot_id,
    get_segment_share_percent_from_snapshot,
    compute_consolidated_sales_millions,
)

def main():
    parser = argparse.ArgumentParser(
        description="Derive Motorola's consolidated net sales for 2007 using the augmented synthetic DB & toolset."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 – Identify the business segment of interest --------------------
    segment_name = "Enterprise Mobility Solutions"
    segment_id = get_segment_id_by_name(segment_name)

    # Step 2 – Obtain the segment's own net sales (in millions) for 2007 ----
    year = 2007
    segment_sales_2007 = get_financial_metric_value(segment_id, year, "net_sales")

    # Step 3 – Retrieve the share-of-consolidated percentage ---------------
    snapshot_id = get_share_snapshot_id(year)
    share_percent_2007 = get_segment_share_percent_from_snapshot(snapshot_id, segment_id)

    # Step 4 – Compute the company-wide consolidated net sales -------------
    consolidated_sales_2007 = compute_consolidated_sales_millions(
        segment_sales_2007, share_percent_2007
    )

    # Step 5 – Persist the answer in the requested format ------------------
    answer_str = f"{consolidated_sales_2007:.2f}"
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
