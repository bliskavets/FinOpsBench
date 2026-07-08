import argparse
from tools_augmented import (
    list_business_units,
    aggregate_vehicle_counts,
    get_fuel_share_percent,
    calculate_absolute_number_from_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute number of CNG vehicles for 2017 using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    target_year = 2017

    # Step 1: determine which business units exist
    business_units = list_business_units()

    # Step 2: calculate total fleet size in the target year by summing vehicle counts across units
    total_fleet = aggregate_vehicle_counts(target_year, business_units)

    # Step 3: fetch the percentage share of CNG-powered vehicles for the same year
    cng_share_pct = get_fuel_share_percent(target_year, "CNG")

    # Step 4: convert percentage into absolute number of vehicles
    cng_vehicle_count = calculate_absolute_number_from_percentage(cng_share_pct, total_fleet)

    # Output the result
    with open(args.output, "w") as f:
        f.write(str(cng_vehicle_count))

if __name__ == "__main__":
    main()
