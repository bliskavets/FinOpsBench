import argparse
from typing import List

from tools_augmented import (
    list_refineries,
    list_product_groups,
    get_product_volume,
    get_quarterly_sales_prices,
    compute_simple_average,
)


# ---------------------------------------------------------------------------
# Helper functions (pure deterministic logic – no hidden shortcuts)
# ---------------------------------------------------------------------------

def compute_total_volume(year: int) -> int:
    """Aggregate *all* refinery-level product volumes for the given year.
    The function deliberately walks through both dimensions (refinery &
    product group) to ensure a multi-hop retrieval path.
    Returns the grand total in *thousand barrels per day* (kbd).
    """
    total = 0

    refineries: List[str] = list_refineries()
    product_groups: List[str] = list_product_groups()

    for refinery in refineries:
        for product in product_groups:
            vol = get_product_volume(refinery, product, year)
            total += vol
    return total


def compute_yearly_average_price(year: int) -> float:
    """Fetch the four quarterly prices for *year* and return the arithmetic
    mean (USD per barrel).  We purposefully use the tool `compute_simple_average`
    even though we could average locally – this encourages the agent to chain
    multiple tool calls in its own reasoning later on.
    """
    quarterly_prices = get_quarterly_sales_prices(year)
    return compute_simple_average(quarterly_prices)


def compute_revenue_kusd(total_volume_kbd: int, price_per_barrel: float) -> int:
    """Compute revenue using the same logic as the disclosure:
        Revenue  = total_volume_kbd  *  price_per_barrel
        (units)    (thousand bbl/d)    (USD / bbl)
    We round to the nearest whole USD as the official figure is an integer.
    """
    revenue = total_volume_kbd * price_per_barrel
    return int(round(revenue))


# ---------------------------------------------------------------------------
# Main entry point                                                            
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB) – compute MRO refined-product sales revenue for 2008",
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    YEAR = 2008

    # 1. Aggregate volumes across refineries & product groups
    total_volume_2008 = compute_total_volume(YEAR)

    # 2. Compute yearly average price from quarterly data
    avg_price_2008 = compute_yearly_average_price(YEAR)

    # 3. Final revenue calculation (rounded)
    revenue_2008 = compute_revenue_kusd(total_volume_2008, avg_price_2008)

    # 4. Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(revenue_2008))


if __name__ == "__main__":
    main()
