import argparse
from pathlib import Path

# Import the richer, augmented toolset
from tools_augmented import (
    list_lease_types,
    list_year_buckets_for_lease_type,
    get_lease_payment,
    get_asset_allocation_percentage,
)


def derive_capital_locomotive_amount() -> int:
    """Follow a deliberate multi-hop chain of reasoning over the augmented toolset
    to compute the dollar amount (in millions) of capital-lease payments that
    relate to locomotives.

    Steps:
    1. Discover all lease types and identify the canonical *capital* lease bucket.
       (In a real-world setting there might be multiple lease types so we do not
       hard-code the string.)
    2. Enumerate the year buckets for the capital leases and retrieve the payment
       amount for each bucket.
    3. Aggregate those amounts to obtain the total future minimum capital-lease
       payments (in millions).
    4. Obtain the percentage of those payments that is attributable to
       locomotives from the asset-mix table.
    5. Multiply, round to the nearest whole million (as the disclosure is given
       in millions), and return as an integer.
    """

    # Step 1 – find the lease type labelled "capital"
    lease_types = list_lease_types()
    try:
        capital_lease_type = next(lt for lt in lease_types if lt.lower() == "capital")
    except StopIteration:
        raise RuntimeError("No 'capital' lease type found in the database – data integrity error.")

    # Step 2 – iterate through all disclosed year buckets for capital leases
    year_buckets = list_year_buckets_for_lease_type(capital_lease_type)

    # Step 3 – sum the payments (in millions)
    total_capital_millions = 0.0
    for bucket in year_buckets:
        payment = get_lease_payment(capital_lease_type, bucket)
        total_capital_millions += payment

    # Step 4 – obtain locomotive allocation percentage
    loco_percent = get_asset_allocation_percentage(capital_lease_type, "locomotives")  # e.g., 94.0

    # Step 5 – compute amount attributable to locomotives and round
    amount_loco_millions = round(total_capital_millions * loco_percent / 100.0)

    return int(amount_loco_millions)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the capital-lease payments related to locomotives (in millions) using the augmented DB/toolset.",
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written as plain text.")
    args = parser.parse_args()

    answer = derive_capital_locomotive_amount()

    # Persist the result so the evaluation harness can compare it.
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
