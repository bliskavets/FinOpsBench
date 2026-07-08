import argparse

from tools_augmented import (
    get_payment_amount,
    get_adjustment_amount,
    compute_percentage,
)


def main():
    """Compute the requested percentage using ONLY the public tools that exist
    in the *augmented* environment.  We purposefully reconstruct the post-
    compensation total ourselves (instead of fetching the pre-computed
    `total` figure) so that the solution path exercises more than one hop.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Gather the granular building blocks for the year of interest
    # --------------------------------------------------------------
    YEAR = 2013

    # a) Part (numerator) – deferred acquisition payments
    deferred_payments = get_payment_amount(YEAR, "deferred_acquisition_payments")

    # b) Whole (denominator) – we rebuild it from its constituents
    total_before_adj = get_payment_amount(
        YEAR, "total_contingent_acquisition_payments"
    )
    cash_comp_expense = get_adjustment_amount(YEAR, "cash_compensation_expense")

    total_after_adj = total_before_adj + cash_comp_expense  # note: expense is negative

    # --------------------------------------------------------------
    # 2. Convert to percentage in human-readable form (one decimal)
    # --------------------------------------------------------------
    answer = compute_percentage(deferred_payments, total_after_adj, decimals=1)

    # --------------------------------------------------------------
    # 3. Persist the result for downstream evaluation
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
