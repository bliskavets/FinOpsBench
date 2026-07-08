import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_all_regions,
    get_region_id,
    get_monthly_industrial_packaging_sales,
    get_total_industrial_packaging_sales,
)


TARGET_REGION_CANONICAL = "north america"
TARGET_YEAR = 2013


def find_region_name() -> str:
    """Locate the exact stored spelling for the canonical target region."""
    for name in list_all_regions():
        if name.lower() == TARGET_REGION_CANONICAL:
            return name  # return original case-preserved name
    raise ValueError("Target region not found in database.")


def compute_yearly_sales_from_monthly(monthly_mn: List[float]) -> float:
    """Sum monthly values (millions) and convert to billions with 3-dec precision."""
    yearly_mn = sum(monthly_mn)  # in millions
    yearly_bn = round(yearly_mn / 1_000, 3)  # to billions
    return yearly_bn


def compute_percentage(part: float, whole: float) -> str:
    if whole == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    pct = round((part / whole) * 100)
    return f"{pct}%"


def main(output_path: str):
    # 1) Resolve region name and obtain its internal ID (two hops)
    region_name = find_region_name()
    region_id = get_region_id(region_name)

    # 2) Obtain monthly sales (third hop) and aggregate to yearly value
    monthly_vals = get_monthly_industrial_packaging_sales(TARGET_YEAR, region_id)
    na_sales_billion = compute_yearly_sales_from_monthly(monthly_vals)

    # 3) Obtain total industrial packaging sales for the year (fourth hop)
    total_sales_billion = get_total_industrial_packaging_sales(TARGET_YEAR)

    # 4) Compute final answer
    answer = compute_percentage(na_sales_billion, total_sales_billion)

    # 5) Persist
    with open(output_path, "w") as fout:
        fout.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Augmented correct plan to compute North American share of Industrial Packaging sales (2013).")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)