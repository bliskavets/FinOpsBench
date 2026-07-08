import argparse
from tools import (
    list_lease_payment_periods_starting_after,
    get_lease_payment_amount,
    get_total_future_lease_payments,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of future minimum rental payments due after 2022 using provided tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to output file where the answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify all lease-payment periods that *start* after 2022.
    # ------------------------------------------------------------------
    periods_after_2022 = list_lease_payment_periods_starting_after(2022)

    # ------------------------------------------------------------------
    # 2. Sum the dollar amounts for those periods.
    # ------------------------------------------------------------------
    payments_after_2022 = 0.0
    for period in periods_after_2022:
        payments_after_2022 += get_lease_payment_amount(period)

    # ------------------------------------------------------------------
    # 3. Retrieve the grand total of future minimum rental payments.
    # ------------------------------------------------------------------
    total_future_payments = get_total_future_lease_payments()

    # ------------------------------------------------------------------
    # 4. Compute the percentage (rounded to the nearest whole number).
    # ------------------------------------------------------------------
    percentage = round(payments_after_2022 / total_future_payments * 100)

    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
