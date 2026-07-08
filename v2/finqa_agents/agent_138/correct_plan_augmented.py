import argparse

from tools_augmented import get_segment_metric_value, calculate_percentage_change


def main():
    """Derive the growth rate of Space Systems net sales from 2014 to 2015
    using the higher-level abstraction tools defined in `tools_augmented.py`.

    The steps mirror how a competent agent would reason:
    1. Retrieve the raw net-sales figures for both years via the dedicated
       retrieval helper (`get_segment_metric_value`).
    2. Feed those two numbers into the math helper
       (`calculate_percentage_change`) to obtain the relative change with one
       decimal precision.
    3. Persist the resulting string (e.g. "-1.1%") to the location supplied by
       the orchestration harness via --output.
    """
    parser = argparse.ArgumentParser(
        description="Compute the 2014→2015 growth rate for Space Systems net sales."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Gather base facts from the augmented DB via the domain tools
    # ------------------------------------------------------------------
    net_sales_2014 = get_segment_metric_value(2014, "Space Systems", "net_sales")
    net_sales_2015 = get_segment_metric_value(2015, "Space Systems", "net_sales")

    # ------------------------------------------------------------------
    # 2) Transform facts → requested KPI (percentage change)
    # ------------------------------------------------------------------
    growth_rate = calculate_percentage_change(net_sales_2014, net_sales_2015, precision=1)

    # ------------------------------------------------------------------
    # 3) Output the answer so that the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(growth_rate)


if __name__ == "__main__":
    main()
