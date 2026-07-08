import argparse
from tools_augmented import (
    year_over_year_net_revenue_change,
    driver_base_impact,
    driver_adjustments_total,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute share of 2004 net-revenue change attributable to the volume/weather driver using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Total change in net revenue for 2004 vs 2003
    # ------------------------------------------------------------------
    total_change_mn = year_over_year_net_revenue_change(2004)  # millions

    # ------------------------------------------------------------------
    # 2. Final impact of the volume/weather driver (base + adjustments)
    # ------------------------------------------------------------------
    base_impact_mn = driver_base_impact(2004, "volume_weather")
    adjustments_mn = driver_adjustments_total(2004, "volume_weather")  # expected to be 0.0 but keep generic
    final_driver_impact_mn = base_impact_mn + adjustments_mn

    # ------------------------------------------------------------------
    # 3. Compute percentage share
    # ------------------------------------------------------------------
    share_pct = (final_driver_impact_mn / total_change_mn) * 100
    answer = f"{round(share_pct, 1)}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()