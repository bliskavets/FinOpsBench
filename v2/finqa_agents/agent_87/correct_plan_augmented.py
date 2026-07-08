import argparse
from tools_augmented import (
    get_base_revenue,
    get_total_revenue_adjustments,
)


def compute_net_revenue(company: str, year: int) -> int:
    """Reconstruct net-revenue as  base + Σ(adjustments)."""
    base = get_base_revenue(company, year)
    if base is None:
        raise ValueError(f"Missing base revenue for {company} {year}")

    adjustments = get_total_revenue_adjustments(company, year)
    # If there are no adjustment rows, the helper returns ``None`` – treat as 0.
    total_adj = adjustments or 0
    return base + total_adj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    company = "Entergy Wholesale Commodities"

    # First hop – fetch base revenue for both years
    # Second hop – fetch summed adjustments for both years
    # Third – arithmetic to obtain YoY change
    net_2014 = compute_net_revenue(company, 2014)
    net_2015 = compute_net_revenue(company, 2015)

    net_change = net_2015 - net_2014  # expected −558 (in millions USD)

    with open(args.output, "w") as fp:
        fp.write(str(net_change))


if __name__ == "__main__":
    main()