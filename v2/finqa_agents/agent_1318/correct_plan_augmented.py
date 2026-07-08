import argparse

from tools_augmented import (
    list_year_labels_for_period,
    get_yearly_rental_payment,
    get_overall_future_total,
)


def compute_percentage_for_next_24_months() -> float:
    """Compute what share of *all* future minimum rental payments falls within
    the logical period called ``next_24_months``.

    The computation purposefully *does not* rely on the convenience summary
    stored in ``rental_payment_summaries``.  Instead, it demonstrates a
    multi-step pathway that first discovers which year-labels belong to the
    period and then aggregates their individual amounts.
    """

    # 1. Discover which yearly labels are part of the period.
    year_labels = list_year_labels_for_period("next_24_months")  # e.g. ["2011", "2012"]

    if not year_labels:
        raise RuntimeError("No year labels associated with the 'next_24_months' period – schema error.")

    # 2. Retrieve each yearly commitment and sum them up (amounts are in thousands).
    period_total = sum(get_yearly_rental_payment(label) for label in year_labels)

    # 3. Fetch the grand total of *all* future commitments.
    overall_total = get_overall_future_total()

    # 4. Compute the percentage share.
    percentage = (period_total / overall_total) * 100

    # 5. Match rounding convention used in the disclosure (single decimal place).
    return round(percentage, 1)


def main():
    parser = argparse.ArgumentParser(description="Derive the rental-payment share for the next 24 months.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    answer_str = f"{compute_percentage_for_next_24_months()}%"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
