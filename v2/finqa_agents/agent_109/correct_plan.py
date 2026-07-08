import argparse
from tools import (
    get_available_fuel_hedge_years,
    get_gallons_hedged,
    calculate_ratio,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the ratio of gallons hedged in 2014 to 2016 using tools abstraction.")
    parser.add_argument("--output", required=True, help="File path where the final answer will be written.")
    args = parser.parse_args()

    # 1. Discover what hedge-data years are present in the DB (demonstrates an exploratory step)
    years_available = get_available_fuel_hedge_years()
    if 2014 not in years_available or 2016 not in years_available:
        raise ValueError("Required years (2014, 2016) not present in database.")

    # 2. Retrieve the gallons hedged for 2014 and 2016 via the provided tool abstraction
    gallons_2014 = get_gallons_hedged(2014)
    gallons_2016 = get_gallons_hedged(2016)

    # 3. Calculate their ratio using the higher-level utility tool
    ratio = calculate_ratio(gallons_2014, gallons_2016)

    # 4. Persist the answer as a plain string
    with open(args.output, "w") as f:
        # Ensure the format matches the expected answer representation (no trailing zeros like 2.25)
        f.write(str(ratio))


if __name__ == "__main__":
    main()
