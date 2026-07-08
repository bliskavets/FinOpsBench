import argparse
from pathlib import Path

# Import tools created in tools.py
from tools import (
    get_segment_id_by_name,
    get_segment_net_sales_millions,
    get_segment_share_percent,
    compute_consolidated_sales_millions,
)

def main():
    parser = argparse.ArgumentParser(description="Compute consolidated net sales for 2007.")
    parser.add_argument("--output", required=True, help="Where to store the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the segment we are interested in
    # ------------------------------------------------------------------
    segment_name = "Enterprise Mobility Solutions"
    segment_id = get_segment_id_by_name(segment_name)

    # ------------------------------------------------------------------
    # 2) Pull the required numeric facts from the database via tools
    # ------------------------------------------------------------------
    year = 2007
    segment_sales_2007 = get_segment_net_sales_millions(segment_id, year)
    share_percent_2007 = get_segment_share_percent(segment_id, year)

    # ------------------------------------------------------------------
    # 3) Compute consolidated net sales using the helper tool
    # ------------------------------------------------------------------
    consolidated_sales_2007 = compute_consolidated_sales_millions(
        segment_sales_2007, share_percent_2007
    )

    # Round to 2 decimal places to match expected answer format
    answer_str = f"{consolidated_sales_2007:.2f}"

    # ------------------------------------------------------------------
    # 4) Persist the answer for evaluation
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer_str)

if __name__ == "__main__":
    main()
