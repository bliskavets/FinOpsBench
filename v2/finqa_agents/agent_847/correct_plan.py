import argparse
from typing import List, Tuple
from tools import get_refined_product_volumes, get_average_sales_price


def aggregate_total_volume(vol_rows: List[Tuple[str, int]]) -> int:
    """Sum the individual product group volumes (in thousand barrels per day)."""
    return sum(v for _name, v in vol_rows)


def compute_revenue(total_volume_kbd: int, price_per_barrel: float) -> int:
    """
    Revenue = (total thousand barrels / day) * (USD per barrel)
    The reference answer is reported as the nearest whole dollar, so we round.
    """
    revenue = total_volume_kbd * price_per_barrel
    return int(round(revenue))


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan – compute MRO refined product sales revenue for 2008 using tools.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # 1. Retrieve individual product volumes for 2008 (kbd)
    volumes_2008 = get_refined_product_volumes(2008)

    # 2. Aggregate to obtain total refined-product volume
    total_volume_2008 = aggregate_total_volume(volumes_2008)

    # 3. Fetch average sales price per barrel for 2008
    avg_price_2008 = get_average_sales_price(2008)

    # 4. Compute revenue and round to whole dollars
    revenue_2008 = compute_revenue(total_volume_2008, avg_price_2008)

    # 5. Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(revenue_2008))


if __name__ == "__main__":
    main()
