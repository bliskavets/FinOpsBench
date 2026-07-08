import argparse
from tools_augmented import (
    get_available_regions_for_segment_year,
    get_segment_region_net_sales,
    get_company_total_net_sales,
    calculate_percentage,
)


def compute_segment_sales(segment_name: str, fiscal_year: int) -> int:
    """Aggregate regional sales to get the segment-level figure."""
    # 1-hop: discover which regions hold numbers for that segment/year
    regions = get_available_regions_for_segment_year(segment_name, fiscal_year)

    # 2-hop (+ loop): pull each regional number and sum them up
    total = 0
    for region in regions:
        regional_sales = get_segment_region_net_sales(segment_name, fiscal_year, region)
        total += regional_sales
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Derive the share of Food and Ingredients sales in the company’s FY-2005 total."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be stored")
    args = parser.parse_args()

    target_segment = "Food and Ingredients"
    target_year = 2005

    # Step A: compute segment-level 2005 net-sales by summing its regional components
    food_ing_sales_2005 = compute_segment_sales(target_segment, target_year)

    # Step B: fetch company-wide total 2005 net-sales (single hop)
    company_total_2005 = get_company_total_net_sales(target_year)

    # Step C: percentage calculation
    answer = calculate_percentage(food_ing_sales_2005, company_total_2005)

    # Persist answer for evaluation
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
