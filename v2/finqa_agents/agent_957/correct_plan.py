import argparse
from tools import get_financial_metric_amount, calculate_percentage


def main():
    parser = argparse.ArgumentParser(description="Compute Entergy New Orleans 2003 net-income-to-net-revenue ratio using available tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    company = "Entergy New Orleans"
    fiscal_year = 2003

    # Step 1 – fetch the two required monetary figures (in millions USD)
    net_income = get_financial_metric_amount(company, fiscal_year, "Net Income")
    net_revenue = get_financial_metric_amount(company, fiscal_year, "Net Revenue")

    # Step 2 – calculate the ratio as a percentage string with two-decimal precision
    answer = calculate_percentage(net_income, net_revenue, precision=2)

    # Step 3 – write the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()