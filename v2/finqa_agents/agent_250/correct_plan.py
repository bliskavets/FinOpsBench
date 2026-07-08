import argparse
from tools import list_net_revenue_years, get_net_revenue


def compute_net_change() -> float:
    """Compute net change in net revenue from the earliest to the latest year."""
    years = list_net_revenue_years()
    if len(years) < 2:
        raise ValueError("Need at least two years to compute a change.")

    # According to the scenario we need 2008 minus 2007. We will derive those
    # years generically: earliest (reference) and latest (comparison).
    base_year = min(years)
    compare_year = max(years)

    base_revenue = get_net_revenue(base_year)
    compare_revenue = get_net_revenue(compare_year)

    # One-decimal rounding because the table shows one decimal place.
    return round(compare_revenue - base_revenue, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    net_change = compute_net_change()

    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()