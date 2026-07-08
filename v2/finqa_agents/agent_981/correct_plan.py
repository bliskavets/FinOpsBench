import argparse
from decimal import Decimal, ROUND_HALF_UP

from tools import (
    get_capital_lease_payment,
    get_total_minimum_lease_payments,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # 1. Fetch the payment scheduled for the specific year (2020)
    payment_2020 = get_capital_lease_payment("2020")
    if payment_2020 is None:
        raise RuntimeError("Could not locate 2020 payment in the database")

    # 2. Fetch the aggregate total minimum lease payments value
    total_min_payments = get_total_minimum_lease_payments()

    # 3. Compute the percentage share of 2020 payments in the grand total
    pct = (Decimal(payment_2020) / Decimal(total_min_payments)) * 100

    # 4. Round to nearest whole percentage as in disclosure (“12%”)
    pct_str = f"{int(pct.quantize(Decimal('1'), rounding=ROUND_HALF_UP))}%"

    # 5. Persist the answer
    with open(args.output, "w") as f:
        f.write(pct_str)


if __name__ == "__main__":
    main()
