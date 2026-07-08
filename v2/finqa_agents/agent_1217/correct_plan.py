import argparse

from tools import get_net_revenue_for_year, calculate_percentage_change


def main(output_path: str) -> str:
    """Compute 2013 growth rate in net revenue and write it to *output_path*."""

    # 1. Fetch the two yearly figures from the synthetic database via provided tools
    revenue_2012 = get_net_revenue_for_year(2012)
    revenue_2013 = get_net_revenue_for_year(2013)

    # 2. Compute the percentage change using the helper tool
    growth_percent = calculate_percentage_change(revenue_2012, revenue_2013)

    # 3. Format according to the reporting convention, e.g. '-2.8%'
    answer = f"{growth_percent:.1f}%"  # negative sign preserved automatically

    # 4. Persist the result so the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
