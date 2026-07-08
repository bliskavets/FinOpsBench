import argparse

from tools_augmented import (
    get_company_id,
    get_fiscal_year_id,
    get_metric_amount_millions,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute Entergy New Orleans 2003 Net Income as a percentage of Net Revenue using augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ---------------- PLAN ---------------- #
    # 1. Identify company id for Entergy New Orleans
    company_name = "Entergy New Orleans"
    company_id = get_company_id(company_name)

    # 2. Obtain fiscal_years.id for 2003
    fiscal_year = 2003
    fy_id = get_fiscal_year_id(company_id, fiscal_year)

    # 3. Retrieve Net Income and Net Revenue (in millions USD)
    net_income = get_metric_amount_millions(fy_id, "Net Income")
    net_revenue = get_metric_amount_millions(fy_id, "Net Revenue")

    # 4. Compute percentage with two-decimal precision
    answer = calculate_percentage(net_income, net_revenue, precision=2)

    # 5. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
