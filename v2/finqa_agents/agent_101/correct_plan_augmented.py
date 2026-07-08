import argparse

from tools_augmented import (
    list_segments,
    list_metrics_for_segment,
    list_years_for_metric,
    get_metric_value,
    calculate_growth_rate,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path where the final answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the correct segment among all available ones.
    # ------------------------------------------------------------------
    segments = list_segments()
    if "Aeronautics" not in segments:
        raise RuntimeError("Aeronautics segment not present in the database")
    segment = "Aeronautics"

    # ------------------------------------------------------------------
    # 2) Ensure that the relevant metric exists for this segment.
    # ------------------------------------------------------------------
    metrics = list_metrics_for_segment(segment)
    if "operating_profit" not in metrics:
        raise RuntimeError("operating_profit metric missing for Aeronautics")
    metric = "operating_profit"

    # ------------------------------------------------------------------
    # 3) Validate that both 2010 and 2011 values are available.
    # ------------------------------------------------------------------
    years_available = list_years_for_metric(segment, metric)
    for yr in (2010, 2011):
        if yr not in years_available:
            raise RuntimeError(f"Required year {yr} not found for {segment} – {metric}")

    # ------------------------------------------------------------------
    # 4) Retrieve the two yearly values.
    # ------------------------------------------------------------------
    profit_2010 = get_metric_value(segment, metric, 2010)
    profit_2011 = get_metric_value(segment, metric, 2011)

    # ------------------------------------------------------------------
    # 5) Compute growth rate.
    # ------------------------------------------------------------------
    growth_rate = calculate_growth_rate(profit_2010, profit_2011)

    # ------------------------------------------------------------------
    # 6) Produce answer string.
    # ------------------------------------------------------------------
    answer = f"{growth_rate}%"

    # ------------------------------------------------------------------
    # 7) Write out answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
