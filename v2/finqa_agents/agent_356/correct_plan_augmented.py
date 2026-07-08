import argparse
from tools_augmented import (
    list_available_years,
    list_major_rating_agencies,
    get_collateral_payment_for_agency,
)


def compute_total_for_notch(year: int, notch_level: int) -> int:
    """Helper that aggregates collateral payments across *major* agencies."""
    total = 0
    for agency in list_major_rating_agencies():
        payment = get_collateral_payment_for_agency(year, agency, notch_level)
        total += payment
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    target_year = 2012

    # Optional sanity-check that the year is present in the DB
    if target_year not in list_available_years():
        raise RuntimeError(f"Year {target_year} missing in the augmented DB")

    # Step-1: aggregate payments for each downgrade severity over major agencies
    one_notch_total = compute_total_for_notch(target_year, notch_level=1)
    two_notch_total = compute_total_for_notch(target_year, notch_level=2)

    # Step-2: compute the requested difference
    difference = two_notch_total - one_notch_total

    # Persist the result
    with open(args.output, "w") as fp:
        fp.write(str(difference))


if __name__ == "__main__":
    main()