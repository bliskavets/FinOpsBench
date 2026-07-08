import argparse
from tools_augmented import (
    fetch_product_revenue,
    fetch_service_revenue,
    fetch_total_discounts,
    fetch_income_statement_metric,
    compute_net_revenue,
    calculate_ratio,
    to_percentage,
)

"""
correct_plan_augmented.py
-------------------------
This script encodes the ground-truth chain-of-thought for the AUGMENTED
synthetic environment.  Every numeric value is obtained exclusively through
public tools in tools_augmented.py; no hidden literals from the database are
embedded here.  The algorithm mirrors the steps a capable agent must discover:

  1. Retrieve each revenue component for fiscal-year 2006.
  2. Aggregate them to derive Net Revenue.
  3. Fetch Net Income for the same year.
  4. Compute the Profit-Margin ratio and express it as a percentage string.
  5. Persist the final answer to the location given by --output.
"""

def main(output_path: str):
    # ---------------------------------------------------------------------
    # 1) Gather granular revenue figures
    # ---------------------------------------------------------------------
    product_rev_2006 = fetch_product_revenue(2006)
    service_rev_2006 = fetch_service_revenue(2006)
    discounts_2006 = fetch_total_discounts(2006)

    # ---------------------------------------------------------------------
    # 2) Combine components to recover Net Revenue for 2006
    # ---------------------------------------------------------------------
    net_revenue_2006 = compute_net_revenue(
        product_rev_2006, service_rev_2006, discounts_2006
    )

    # ---------------------------------------------------------------------
    # 3) Obtain 2006 Net Income directly from the income_components table
    # ---------------------------------------------------------------------
    net_income_2006 = fetch_income_statement_metric(2006, "net_income")

    # ---------------------------------------------------------------------
    # 4) Convert to profit-margin (%) and pretty-print
    # ---------------------------------------------------------------------
    margin_ratio = calculate_ratio(net_income_2006, net_revenue_2006)
    answer = to_percentage(margin_ratio, decimals=1)

    # ---------------------------------------------------------------------
    # 5) Write out the answer for the evaluation harness
    # ---------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute pro-forma 2006 net profit margin using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Output file path for the answer")
    args = parser.parse_args()
    main(args.output)
