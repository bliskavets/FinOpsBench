import argparse
from tools import (
    get_companywide_vehicle_count,
    get_fleet_cng_share_percent,
    calculate_absolute_number_from_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute # of vehicles converted to CNG using helper tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – retrieve the raw facts via the exposed tools
    total_vehicles = get_companywide_vehicle_count()
    cng_share_pct = get_fleet_cng_share_percent()

    # Step 2 – derive the absolute number through a reusable arithmetic helper
    cng_vehicles = calculate_absolute_number_from_percentage(cng_share_pct, total_vehicles)

    # Persist the answer so that the evaluation harness can pick it up
    with open(args.output, "w") as f:
        f.write(str(cng_vehicles))


if __name__ == "__main__":
    main()
