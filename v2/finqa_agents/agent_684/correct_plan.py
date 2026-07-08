import argparse
from typing import Optional

# Import the tools created in step-3
from tools import (
    get_total_industrial_packaging_sales,
    list_industrial_packaging_regions,
    get_industrial_packaging_sales_by_region,
)


TARGET_REGION_KEYWORDS = [
    "north america",  # canonical form
]


def find_region_name(year: int) -> Optional[str]:
    """Return the exact region string stored in the DB that matches our target."""
    for region in list_industrial_packaging_regions(year):
        if region.lower() in TARGET_REGION_KEYWORDS:
            return region  # return the original DB spelling
    return None


def compute_percentage(numerator: float, denominator: float) -> str:
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    pct = round((numerator / denominator) * 100)
    return f"{pct}%"


def main(output_path: str):
    year = 2013

    # 1-hop: discover which regions exist for 2013
    region_name = find_region_name(year)
    if region_name is None:
        raise ValueError("North American region not found in the database for the target year.")

    # 2-hop: retrieve the regional sales figure
    na_sales = get_industrial_packaging_sales_by_region(year, region_name)

    # 3-hop: retrieve the total sales figure
    total_sales = get_total_industrial_packaging_sales(year)

    answer = compute_percentage(na_sales, total_sales)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of North-American industrial packaging sales vs. total in 2013.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
