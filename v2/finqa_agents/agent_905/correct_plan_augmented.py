import argparse

from tools_augmented import (
    get_year_id,
    get_operating_lease_payment_by_year_id,
    get_category_id,
    get_total_future_payments_for_category,
)


def compute_percentage_for_2016_operating_leases() -> str:
    """Return the percentage share of 2016 operating-lease payments in the
    total minimum future operating-lease payments.

    Steps (mirrors the intended multi-hop path):
        1. Resolve the textual year label ("2016") to its internal year_id.
        2. Using that year_id, fetch the 2016 operating-lease payment amount.
        3. Resolve the textual lease category ("operating") to its category_id.
        4. Using that category_id, fetch the total minimum future payments for
           the operating category.
        5. Compute and format the percentage with one decimal place.
    """

    # 1. year label → year_id
    year_label = "2016"
    year_id = get_year_id(year_label)
    if year_id is None:
        raise ValueError(f"Year label '{year_label}' not found in DB")

    # 2. year_id → payment (in thousands)
    payment_2016 = get_operating_lease_payment_by_year_id(year_id)
    if payment_2016 is None:
        raise ValueError("Operating-lease payment for 2016 not found")

    # 3. category name → category_id
    category_name = "operating"
    category_id = get_category_id(category_name)
    if category_id is None:
        raise ValueError("Operating lease category not found in DB")

    # 4. category_id → total future payments (in thousands)
    total_payments = get_total_future_payments_for_category(category_id)
    if total_payments in (None, 0):
        raise ValueError("Total future payments for operating leases not found or zero")

    # 5. Compute percentage (no need to scale because both numbers are in thousands)
    percent = (payment_2016 / total_payments) * 100.0
    return f"{round(percent, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Produce the correct answer using augmented tools")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_percentage_for_2016_operating_leases()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
