import argparse

from tools_augmented import (
    get_entity_id,
    get_metric_id,
    get_period_id,
    get_metric_value_by_ids,
    calculate_percentage_change,
    format_percentage,
)


def main():
    """Derive the required answer using *only* the augmented tool chain.

    Logical roadmap (multi-hop):
        1. Resolve textual identifiers ("Citi", metric name, year/quarter) to
           their internal surrogate keys via dedicated lookup helpers.
        2. Retrieve the numeric metric values for year-end 2016 and 2017 using
           the ID-based accessor.
        3. Compute the percentage change (increase) utilising the numeric
           helper.
        4. Convert the result to a human-readable percentage string as required
           by the question prompt.
    """

    parser = argparse.ArgumentParser(
        description="Compute the percentage increase of Citi's HQLa in excess of net outflows from 2016 to 2017 using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the final answer string will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve IDs
    # ------------------------------------------------------------------
    citi_id = get_entity_id("Citi")
    metric_id = get_metric_id("hqla_excess_net_outflows")
    period_2016_id = get_period_id(2016, quarter=4)  # Dec-31 2016
    period_2017_id = get_period_id(2017, quarter=4)  # Dec-31 2017

    # ------------------------------------------------------------------
    # 2. Retrieve metric values (billions USD)
    # ------------------------------------------------------------------
    value_2016 = get_metric_value_by_ids(citi_id, metric_id, period_2016_id)
    value_2017 = get_metric_value_by_ids(citi_id, metric_id, period_2017_id)

    # ------------------------------------------------------------------
    # 3. Calculate percentage increase
    # ------------------------------------------------------------------
    pct_increase = calculate_percentage_change(value_2017, value_2016, decimals=1)

    # ------------------------------------------------------------------
    # 4. Format answer string
    # ------------------------------------------------------------------
    answer_str = format_percentage(pct_increase, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist output
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)

    return answer_str


if __name__ == "__main__":
    main()
