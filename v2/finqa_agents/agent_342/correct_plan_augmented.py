import argparse
from tools_augmented import (
    list_lease_categories,
    list_year_labels_for_category,
    get_lease_payment_amount,
    get_total_lease_payments_for_category,
)

def compute_percentage_due_in_2008_for_operating() -> str:
    """Compute the percentage of total future *operating* lease payments due in 2008."""
    # 1. Ensure that the relevant category exists.
    categories = list_lease_categories()
    if "Operating" not in categories:
        raise ValueError("Category 'Operating' not found in lease categories list.")

    # 2. Verify 2008 is a scheduled year for the Operating category.
    operating_years = list_year_labels_for_category("Operating")
    if "2008" not in operating_years:
        raise ValueError("Year 2008 is not among scheduled payments for Operating leases.")

    # 3. Retrieve the 2008 payment and the overall total for Operating leases.
    payment_2008 = get_lease_payment_amount("Operating", "2008")
    total_operating_payments = get_total_lease_payments_for_category("Operating")

    if payment_2008 is None or total_operating_payments is None:
        raise ValueError("Necessary payment data is missing from the database.")

    # 4. Compute the rounded whole-number percentage.
    percentage = round(payment_2008 / total_operating_payments * 100)

    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of Operating lease payments due in 2008 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_percentage_due_in_2008_for_operating()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
