import argparse
from tools import (
    get_properties_expiring_in_year,
    get_occupied_square_footage,
)


def compute_total_expiring_sqft(target_year: int) -> int:
    """Return the total occupied square footage with leases expiring in *target_year*.

    This is a two-step ("two-hop") calculation:

    1. Retrieve the list of properties with a lease expiration in the given year.
    2. For each of those properties, look up its occupied square footage and
       accumulate the total.
    """
    # First hop – which properties matter for the given year?
    properties_for_year = get_properties_expiring_in_year(target_year)

    # Second hop – for each property, what is its square footage?
    total_sqft = 0
    for prop in properties_for_year:
        sqft = get_occupied_square_footage(prop)
        total_sqft += sqft
    return total_sqft


def main():
    parser = argparse.ArgumentParser(description="Calculate total square footage for expiring leases in a given year.")
    parser.add_argument("--output", required=True, help="Path to write the answer (as plain text).")
    parser.add_argument("--year", type=int, default=2020, help="Target lease-expiration year. Default: 2020")
    args = parser.parse_args()

    answer_int = compute_total_expiring_sqft(args.year)
    answer_str = str(answer_int)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()