import argparse
from pathlib import Path

from tools_augmented import (
    list_commodity_revenues,
    list_route_miles_by_segment,
    sum_numbers,
    millions_to_dollars,
)

# ----------------------------------------------------------------------------
# Deterministic computation – no LLMs involved
# ----------------------------------------------------------------------------

def compute_freight_rev_per_route_mile(company: str = "Union Pacific", year: int = 2009) -> int:
    """Return *freight revenue per route mile* for the given company & year.

    Steps
    -----
    1. Pull all commodity-level freight-revenue figures (in millions).
    2. Sum them to obtain *total freight revenue* (still in millions).
    3. Convert the amount to plain U.S. dollars.
    4. Pull the route-mile counts for each operating segment.
    5. Sum segment miles to obtain *total route miles*.
    6. Divide dollars by miles and round to the nearest whole dollar.
    """
    # 1–3  ▸  Freight revenue (dollars)
    revenues = list_commodity_revenues(company, year)  # [(commodity, rev_mil), ...]
    revenue_millions = sum_numbers(rev for _, rev in revenues)
    revenue_dollars = millions_to_dollars(revenue_millions)

    # 4–5  ▸  Route miles (total)
    miles_rows = list_route_miles_by_segment(company, year)  # [(segment, miles), ...]
    total_miles = sum_numbers(miles for _, miles in miles_rows)

    # 6      ▸  Dollars per mile (rounded)
    return int(round(revenue_dollars / total_miles))


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute freight revenue per route mile – augmented plan.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_freight_rev_per_route_mile()
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
