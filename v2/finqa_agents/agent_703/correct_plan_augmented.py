import argparse
from tools_augmented import (
    get_segment_id,
    get_region_id,
    get_fiscal_year_id,
    get_sales_raw,
    normalize_sales_to_billions,
    compute_percentage,
)


def main():
    """Follow a multi-hop chain using the augmented tools to obtain the answer.

    1. Resolve human-readable labels (segment, region, year) into internal ids.
    2. Fetch *raw* sales numbers for both the global and North-American views
       of Industrial Packaging in 2011.
    3. Convert each raw number to billions of USD using the unit multiplier.
    4. Compute what percentage the NA figure represents of the global figure.
    5. Persist the final answer (e.g., "82%") to the --output path.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --- 1. Resolve IDs ------------------------------------------------------
    seg_id = get_segment_id("Industrial Packaging")
    global_region_id = get_region_id("Global")
    na_region_id = get_region_id("North America")
    fy2011_id = get_fiscal_year_id(2011)

    # --- 2. Retrieve raw sales rows -----------------------------------------
    global_amount_raw, global_unit = get_sales_raw(seg_id, global_region_id, fy2011_id)
    na_amount_raw, na_unit = get_sales_raw(seg_id, na_region_id, fy2011_id)

    # --- 3. Normalize to billions -------------------------------------------
    global_sales_b = normalize_sales_to_billions(global_amount_raw, global_unit)
    na_sales_b = normalize_sales_to_billions(na_amount_raw, na_unit)

    # --- 4. Compute percentage ----------------------------------------------
    percent_int = compute_percentage(na_sales_b, global_sales_b)
    answer = f"{percent_int}%"

    # --- 5. Output -----------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
