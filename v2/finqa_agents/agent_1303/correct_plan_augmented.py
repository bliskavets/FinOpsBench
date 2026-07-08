import argparse
from tools_augmented import (
    fetch_business_unit_id,
    fetch_metric_id,
    fetch_metric_value_by_ids,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Derive answer using augmented toolset.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve identifiers for the entities we care about
    # ------------------------------------------------------------------
    consolidated_unit_id = fetch_business_unit_id("Consolidated")
    nir_metric_id = fetch_metric_id("non_interest_revenue")
    total_rev_net_ie_metric_id = fetch_metric_id("total_revenues_net_of_interest_expense")

    # ------------------------------------------------------------------
    # 2. Retrieve the concrete numeric figures (in millions of dollars)
    # ------------------------------------------------------------------
    nir_2009 = fetch_metric_value_by_ids(consolidated_unit_id, 2009, nir_metric_id)
    total_rev_2009 = fetch_metric_value_by_ids(
        consolidated_unit_id, 2009, total_rev_net_ie_metric_id
    )

    # ------------------------------------------------------------------
    # 3. Compute the requested percentage
    # ------------------------------------------------------------------
    answer = calculate_percentage(nir_2009, total_rev_2009)

    # ------------------------------------------------------------------
    # 4. Persist the result so the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
