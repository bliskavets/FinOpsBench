import argparse

from tools_augmented import (
    list_all_metric_names,
    get_metric_id_by_name,
    get_period_id,
    get_cash_flow_value,
    calculate_percentage,
)


def main():
    """Compute the portion of adjusted consolidated cash flow represented by
    non-tower cash flow for the twelve-month period ending 2006-12-31 using the
    *augmented* tool-set.  The result is written to the file supplied via
    --output.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover the metric IDs we will need.  The auxiliary call to
    #    `list_all_metric_names()` is not strictly required but demonstrates
    #    how one could inspect available metrics before choosing.
    # ------------------------------------------------------------------
    _ = list_all_metric_names()  # ignored – serves only to illustrate exploration
    non_tower_metric_id = get_metric_id_by_name("non_tower")
    adjusted_cf_metric_id = get_metric_id_by_name("adjusted_consolidated")

    # ------------------------------------------------------------------
    # 2. Obtain the period identifier for the 12-month interval ending on
    #    2006-12-31.
    # ------------------------------------------------------------------
    period_id = get_period_id(months=12, period_end="2006-12-31")

    # ------------------------------------------------------------------
    # 3. Pull the raw cash-flow numbers (in thousands of USD).
    # ------------------------------------------------------------------
    non_tower_cf = get_cash_flow_value(non_tower_metric_id, period_id)
    adjusted_cf = get_cash_flow_value(adjusted_cf_metric_id, period_id)

    # ------------------------------------------------------------------
    # 4. Express non-tower CF as a percentage of adjusted consolidated CF.
    # ------------------------------------------------------------------
    answer = calculate_percentage(non_tower_cf, adjusted_cf, decimal_places=1)

    # ------------------------------------------------------------------
    # 5. Persist the result so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
