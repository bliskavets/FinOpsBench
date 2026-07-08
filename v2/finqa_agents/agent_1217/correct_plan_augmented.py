import argparse

from tools_augmented import (
    get_company_id_by_name,
    get_segment_id_by_name,
    get_metric_id_by_name,
    get_financial_metric_value,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# This script executes the *reference* (“gold”) reasoning chain for the
# augmented synthetic environment.  The steps mirror how a competent agent
# should combine the available tools to obtain the growth rate in the net
# revenue of Entergy’s Wholesale Commodities segment for 2013.
# ---------------------------------------------------------------------------


def main(output_path: str) -> str:
    """Derive the 2013 growth rate in net revenue for Entergy Wholesale
    Commodities and persist it to *output_path*.

    The logic intentionally walks through several tool calls so the
    evaluation harness can later verify that an agent is using the same
    (or at least functionally equivalent) multi-hop reasoning trajectory.
    """

    # ---------------------------------------------------------------------
    # 1. Identify the company → segment → metric IDs using helper tools
    # ---------------------------------------------------------------------
    company_id = get_company_id_by_name("Entergy Corporation")

    segment_id = get_segment_id_by_name(
        company_id=company_id, segment_name="Wholesale Commodities"
    )

    metric_id = get_metric_id_by_name("net_revenue")

    # ---------------------------------------------------------------------
    # 2. Fetch the net-revenue values for the two comparison fiscal years
    # ---------------------------------------------------------------------
    revenue_2012 = get_financial_metric_value(segment_id, metric_id, 2012)
    revenue_2013 = get_financial_metric_value(segment_id, metric_id, 2013)

    # ---------------------------------------------------------------------
    # 3. Calculate the percentage change (growth rate) year-over-year
    # ---------------------------------------------------------------------
    growth_pct = calculate_percentage_change(revenue_2012, revenue_2013)

    # Format with one decimal place and a trailing percent sign, e.g. "-2.8%"
    answer = f"{growth_pct:.1f}%"

    # ---------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can pick it up
    # ---------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
