import argparse

# Import the curated tools from the augmented toolkit
from tools_augmented import (
    get_region_gross_margin_million,
    get_region_margin_percent,
    compute_revenue_from_margin,
)


def derive_revenue_north_america_2001() -> float:
    """Follow a three-hop chain to arrive at 2001 North-American revenue.

    Hop-1:   fetch gross-margin (millions)
    Hop-2:   fetch gross-margin percent of revenue
    Hop-3:   compute revenue using the helper that combines the two inputs
    """
    gross_margin = get_region_gross_margin_million("north america", 2001)
    margin_pct   = get_region_margin_percent("north america", 2001)

    # Third hop – derive revenue
    revenue = compute_revenue_from_margin(gross_margin, margin_pct)
    return revenue


def main():
    parser = argparse.ArgumentParser(
        description="Compute 2001 North-American revenues (in millions) using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    revenue_millions = derive_revenue_north_america_2001()

    # Business reports typically round to the nearest whole million
    answer_str = str(int(round(revenue_millions)))

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
