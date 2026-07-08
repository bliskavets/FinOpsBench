import argparse
from tools_augmented import (
    get_property_ids_with_lease_expiring,
    get_property_sqft,
)


def compute_total_expiring_sqft(target_year: int) -> int:
    """Return total occupied square footage for office leases expiring in *target_year*.

    Plan (multi-hop):
    1. Use `get_property_ids_with_lease_expiring` to obtain IDs of properties that
       have an *office* lease expiring in the chosen year.
    2. For each returned property ID, look up its `occupied_sqft` via
       `get_property_sqft`.
    3. Accumulate and return the sum.
    """
    property_ids = get_property_ids_with_lease_expiring(target_year, lease_type="office")

    total_sqft = 0
    for pid in property_ids:
        sqft = get_property_sqft(pid)
        total_sqft += sqft
    return total_sqft


def main():
    parser = argparse.ArgumentParser(
        description="Calculate total square footage of office leases expiring in a given year (augmented DB)."
    )
    parser.add_argument(
        "--year", type=int, default=2020, help="Target lease-expiration year. Default: 2020"
    )
    parser.add_argument("--output", required=True, help="File path to write the numeric answer.")
    args = parser.parse_args()

    answer_int = compute_total_expiring_sqft(args.year)

    # Write answer as plain text so the grading script can compare easily.
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()