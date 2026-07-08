import argparse
from tools_augmented import (
    list_all_business_segments,
    list_all_metrics,
    get_metric_value,
    calculate_difference,
)


def choose_relevant_segment(segments):
    """Pick the only segment that includes the key phrase 'Wholesale Commodities'.

    This keeps the logic independent from hard-coding the exact spelling while
    remaining deterministic given the synthetic DB content.
    """
    for seg in segments:
        if "Wholesale Commodities" in seg:
            return seg
    raise ValueError("Could not find the expected business segment in DB.")


def choose_relevant_metric(metrics):
    """Select 'net_revenue' from the available metric names."""
    for m in metrics:
        if m == "net_revenue":
            return m
    raise ValueError("Required metric 'net_revenue' not present in DB.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the net change in net revenue for 2016 using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be stored.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover the relevant business segment and metric via the tools
    # ------------------------------------------------------------------
    segments = list_all_business_segments()
    segment = choose_relevant_segment(segments)

    metrics = list_all_metrics()
    metric = choose_relevant_metric(metrics)

    # ------------------------------------------------------------------
    # 2) Retrieve the metric values for 2016 and 2015 via abstraction layer
    # ------------------------------------------------------------------
    value_2016 = get_metric_value(segment, metric, 2016)
    value_2015 = get_metric_value(segment, metric, 2015)

    if value_2016 is None or value_2015 is None:
        raise ValueError("Necessary metric values are missing in the database.")

    # ------------------------------------------------------------------
    # 3) Compute the year-over-year change
    # ------------------------------------------------------------------
    net_change = calculate_difference(value_2016, value_2015)

    # ------------------------------------------------------------------
    # 4) Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()