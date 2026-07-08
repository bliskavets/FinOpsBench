import argparse
from tools_augmented import (
    list_regions_for_segment_year,
    get_segment_region_sales_raw,
    convert_to_usd,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of NA consumer packaging sales (augmented DB)")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    segment = "Consumer Packaging"
    year = 2014

    # 1. Discover which regions contribute to the segment in 2014
    regions = list_regions_for_segment_year(segment, year)

    # 2. Aggregate total sales (converted to USD) and capture NA figure separately
    total_sales_usd = 0.0
    na_sales_usd = None

    for region in regions:
        amount, currency = get_segment_region_sales_raw(segment, region, year)
        amount_usd = convert_to_usd(amount, currency, year)
        total_sales_usd += amount_usd
        if region.lower() == "north america":
            na_sales_usd = amount_usd

    if na_sales_usd is None:
        raise ValueError("North America data missing for Consumer Packaging 2014")

    # 3. Compute desired percentage
    pct = compute_percentage(na_sales_usd, total_sales_usd)
    answer = f"{pct}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
