import argparse
from tools import get_vehicle_count, compute_ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # --- Step 1: gather the required raw figures via dedicated tools ---
    residential_vehicles = get_vehicle_count("residential")
    large_container_vehicles = get_vehicle_count("large-container")

    # --- Step 2: perform the calculation using the arithmetic abstraction ---
    ratio = compute_ratio(residential_vehicles, large_container_vehicles)

    # --- Step 3: persist the result for downstream evaluation ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()