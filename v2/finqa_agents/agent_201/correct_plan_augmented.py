import argparse

from tools_augmented import (
    fetch_company_id_by_name,
    fetch_baseline_net_revenue,
    fetch_revenue_adjustments,
    sum_amounts,
    compute_percentage_change,
)

def main():
    parser = argparse.ArgumentParser(description="Compute Entergy Corporation's 2003 net-revenue growth rate (augmented DB version).")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the company inside the DB
    # ------------------------------------------------------------------
    company_id = fetch_company_id_by_name("Entergy Corporation")
    if company_id is None:
        raise ValueError("Company 'Entergy Corporation' not found in database")

    # ------------------------------------------------------------------
    # 2. Retrieve 2002 actual net revenue (stored as baseline)
    # ------------------------------------------------------------------
    revenue_2002 = fetch_baseline_net_revenue(company_id, 2002)
    if revenue_2002 is None:
        raise ValueError("Missing 2002 net-revenue baseline for Entergy Corporation")

    # ------------------------------------------------------------------
    # 3. Reconstruct 2003 actual net revenue
    #    • start from 2003 baseline
    #    • add all 2003 adjustments
    # ------------------------------------------------------------------
    baseline_2003 = fetch_baseline_net_revenue(company_id, 2003)
    if baseline_2003 is None:
        raise ValueError("Missing 2003 net-revenue baseline for Entergy Corporation")

    adjustments_2003 = fetch_revenue_adjustments(company_id, 2003)
    adjustment_amounts = [amt for _label, amt in adjustments_2003]
    total_adjustments_2003 = sum_amounts(adjustment_amounts)

    revenue_2003 = baseline_2003 + total_adjustments_2003

    # ------------------------------------------------------------------
    # 4. Compute percentage growth from 2002 to 2003
    # ------------------------------------------------------------------
    growth_rate_str = compute_percentage_change(revenue_2002, revenue_2003, precision=1)

    # ------------------------------------------------------------------
    # 5. Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(growth_rate_str)

if __name__ == "__main__":
    main()
