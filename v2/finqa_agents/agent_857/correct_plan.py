import argparse
from tools import (
    get_region_gross_margin_millions,
    get_region_margin_percent,
)

def compute_revenue(region: str, year: int) -> float:
    """Compute revenue (in millions) for a given region & year using two hops:
    1. Fetch gross-margin amount (millions)
    2. Fetch gross-margin percentage of revenue
    Revenue = gross_margin / (margin_percent / 100)
    """
    gross_margin = get_region_gross_margin_millions(region, year)
    margin_percent = get_region_margin_percent(region, year)

    if margin_percent == 0:
        raise ZeroDivisionError("Margin percent cannot be zero.")

    return gross_margin / (margin_percent / 100.0)


def main():
    parser = argparse.ArgumentParser(description="Derive 2001 North-American revenue (in millions).")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Step 1: use tool to get gross-margin (millions)
    # Step 2: use tool to get margin-percent
    # Step 3: compute revenue
    revenue_millions = compute_revenue("north america", 2001)

    # Round to nearest whole million for final reporting
    answer = str(int(round(revenue_millions)))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()