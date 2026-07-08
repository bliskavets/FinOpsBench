import argparse

from tools import (
    compute_net_revenue_growth,
    get_net_wholesale_revenue_variance,
    calculate_percentage_contribution,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of net revenue growth attributable to net wholesale revenue."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the computed answer will be written."
    )
    args = parser.parse_args()

    # 1. Determine total growth in net revenue from 2009 to 2010
    total_growth = compute_net_revenue_growth("2009", "2010")

    # 2. Get the specific variance attributed to net wholesale revenue
    wholesale_variance = get_net_wholesale_revenue_variance()

    # 3. Express the variance as a percentage of the total growth
    percentage_answer = calculate_percentage_contribution(wholesale_variance, total_growth)

    # 4. Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_answer)


if __name__ == "__main__":
    main()
