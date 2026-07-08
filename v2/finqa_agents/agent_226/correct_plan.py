import argparse

from tools import (
    get_all_sponsorship_payment_periods,
    get_sponsorship_payment_amount_for_period,
    get_total_future_minimum_sponsorship_payments,
)


def compute_next_12_months_portion() -> str:
    """Compute the percentage of total future minimum sponsorship payments
    that will be due in the next 12 months.

    Strategy (multi-hop):
      1. Retrieve the list of all payment periods.
      2. Identify the first period in that list – it represents the earliest
         upcoming fiscal period, i.e. the next 12-month window.
      3. Query the amount due for that period.
      4. Retrieve the total future minimum sponsorship payments.
      5. Calculate the percentage and format it with one decimal place.
    """
    # Step-1: all period labels (ordered by insertion → chronological)
    periods = get_all_sponsorship_payment_periods()
    if not periods:
        raise RuntimeError("No sponsorship payment periods found in the database.")

    # Step-2: the earliest period is considered the next 12-month obligation window
    next_12m_period = periods[0]

    # Step-3: amount for that earliest period
    next_12m_amount = get_sponsorship_payment_amount_for_period(next_12m_period)

    # Step-4: total future minimum payments
    total_future_payments = get_total_future_minimum_sponsorship_payments()

    # Step-5: compute portion and format
    portion_pct = round((next_12m_amount / total_future_payments) * 100, 1)
    return f"{portion_pct}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute portion of total sponsorship payments due in next 12 months using provided tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer = compute_next_12_months_portion()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
