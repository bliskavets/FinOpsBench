import argparse
from tools_augmented import (
    get_corporate_kpi,
    get_fuel_mix_percentage,
)


def compute_cng_vehicle_count(total_vehicles: float, cng_percentage: float) -> int:
    """Helper to compute the approximate number of CNG-powered vehicles.

    The result is rounded to the nearest whole number using Python's built-in
    round() and then cast to int.
    """
    return int(round(total_vehicles * (cng_percentage / 100.0)))


def main():
    parser = argparse.ArgumentParser(
        description="Derive the approximate count of CNG vehicles using augmented tools",
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve primitives via tools (two-hop plan)
    # ------------------------------------------------------------------
    #   hop 1 → fleet-level KPI that stores the TOTAL vehicle count.
    total_vehicle_count = get_corporate_kpi("fleet_total_vehicle_count")

    #   hop 2 → fuel-mix statistic that tells what share is CNG.
    cng_share_pct = get_fuel_mix_percentage("cng")

    # ------------------------------------------------------------------
    # 2. Combine primitives to reach the final answer
    # ------------------------------------------------------------------
    cng_vehicle_count = compute_cng_vehicle_count(total_vehicle_count, cng_share_pct)

    # ------------------------------------------------------------------
    # 3. Persist result
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(cng_vehicle_count))


if __name__ == "__main__":
    main()
