import argparse
from tools_augmented import (
    list_available_leases,
    get_lease_id_by_name,
    get_earliest_numeric_payment_year_for_lease,
    get_payment_amount_for_year,
    get_total_future_payments_for_lease,
)


def identify_target_lease() -> str:
    """Return the lease name that corresponds to the question context.
    The scenario text references the *Grand Gulf sale and leaseback*.
    We therefore pick the lease whose name contains the words
    "Grand Gulf" and "sale and leaseback" (case-insensitive).
    """
    for lease in list_available_leases():
        name_lc = lease.lower()
        if "grand gulf" in name_lc and "sale" in name_lc and "leaseback" in name_lc:
            return lease
    raise RuntimeError("Target lease not found in available leases list.")


def compute_portion_due_within_next_12_months() -> str:
    """Follow the multi-hop logic using the tool functions to obtain
    the requested percentage (rounded to one decimal place, e.g. 5.3%)."""
    # 1. Locate the proper lease name and its numeric ID.
    target_lease_name = identify_target_lease()
    lease_id = get_lease_id_by_name(target_lease_name)

    # 2. Find the first payment year (earliest numeric year).
    first_year = get_earliest_numeric_payment_year_for_lease(lease_id)

    # 3. Fetch the payment for that year.
    payment_first_year = get_payment_amount_for_year(lease_id, str(first_year))

    # 4. Fetch the total future minimum lease payments for this lease.
    total_future = get_total_future_payments_for_lease(lease_id)

    # 5. Compute the proportion.
    percentage = payment_first_year / total_future * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan (augmented DB) for computing portion due within next 12 months.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_portion_due_within_next_12_months()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
