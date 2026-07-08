import argparse
import math
from tools import (
    get_future_min_lease_payment,
    get_total_future_min_lease_payments,
    list_future_min_lease_year_labels,
)

def compute_percentage_due_in_2008() -> str:
    """Compute the percentage of total future minimum lease payments that is due in 2008."""
    # 1. Verify that the requested year is among the scheduled payment years.
    available_years = list_future_min_lease_year_labels()
    if "2008" not in available_years:
        raise ValueError("Year 2008 is not present in the lease payment schedule.")

    # 2. Fetch the payment for 2008 (in thousands of USD).
    payment_2008 = get_future_min_lease_payment("2008")

    # 3. Fetch the total of all future minimum lease payments.
    total_payments = get_total_future_min_lease_payments()

    # 4. Compute the percentage and round to the nearest whole number.
    percentage = round(payment_2008 / total_payments * 100)

    # 5. Return as a percentage string.
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of future minimum lease payments due in 2008.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_percentage_due_in_2008()

    # Persist the answer so that the evaluation harness can read it later.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
