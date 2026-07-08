import argparse
from decimal import Decimal, ROUND_HALF_UP

from tools_augmented import (
    get_schedule_id_by_description,
    get_payment_amount,
    get_summary_amount,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of 2020 capital-lease payments in the total minimum lease payments, using only the public tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate the relevant schedule (multi-hop step one)
    # ------------------------------------------------------------------
    schedule_id = get_schedule_id_by_description("Capital Lease Obligations")
    if schedule_id is None:
        raise RuntimeError("Could not find 'Capital Lease Obligations' schedule in DB")

    # ------------------------------------------------------------------
    # 2. Retrieve the 2020 payment within that schedule (multi-hop step two)
    # ------------------------------------------------------------------
    payment_2020 = get_payment_amount(schedule_id, "2020")
    if payment_2020 is None:
        raise RuntimeError("Payment for 2020 not found in schedule")

    # ------------------------------------------------------------------
    # 3. Retrieve the total minimum lease payments summary (multi-hop step three)
    # ------------------------------------------------------------------
    total_min_payments = get_summary_amount(schedule_id, "total minimum lease payments")
    if total_min_payments is None:
        raise RuntimeError("Total minimum lease payments summary row missing")

    # ------------------------------------------------------------------
    # 4. Compute the percentage and round to the nearest whole number
    # ------------------------------------------------------------------
    percentage = (Decimal(payment_2020) / Decimal(total_min_payments)) * 100
    percentage_rounded = int(percentage.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    answer = f"{percentage_rounded}%"  # Expected: "12%"

    # ------------------------------------------------------------------
    # 5. Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()