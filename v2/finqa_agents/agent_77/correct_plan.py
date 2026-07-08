import argparse
from tools import (
    get_sales_revenue,
    get_operating_income,
    compute_percentage_ratio,
)


def main():
    parser = argparse.ArgumentParser(
        description="Follow the correct plan using the exposed tools to obtain the answer."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # Step-1: fetch the two raw numbers we need via the abstraction layer
    year = 2013
    quarter = 2  # 2nd quarter

    sales_revenue = get_sales_revenue(year, quarter)        # in millions USD
    operating_income = get_operating_income(year, quarter)  # in millions USD

    # Step-2: compute net margin = operating_income / sales_revenue (as a percentage)
    net_margin_pct = compute_percentage_ratio(operating_income, sales_revenue, decimals=1)

    # Step-3: persist answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(net_margin_pct)


if __name__ == "__main__":
    main()
