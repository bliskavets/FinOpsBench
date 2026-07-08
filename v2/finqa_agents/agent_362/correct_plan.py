import argparse
from tools import get_total_vehicle_count, get_cng_operating_percentage


def compute_cng_vehicle_count(total: int, pct: float) -> int:
    """Helper that converts percentage to an integer vehicle count.
    Rounds to the nearest whole number using the built-in round then casts to int.
    """
    return int(round(total * (pct / 100.0)))


def main():
    parser = argparse.ArgumentParser(description="Compute approximate CNG vehicle count using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # --- Step 1: gather required primitives via tools ---
    total_fleet_size = get_total_vehicle_count()              # first hop
    cng_share_percent = get_cng_operating_percentage()        # second hop

    # --- Step 2: combine primitives to reach final answer ---
    cng_vehicle_count = compute_cng_vehicle_count(total_fleet_size, cng_share_percent)

    # --- Step 3: write the answer ---
    with open(args.output, "w") as f:
        f.write(str(cng_vehicle_count))


if __name__ == "__main__":
    main()