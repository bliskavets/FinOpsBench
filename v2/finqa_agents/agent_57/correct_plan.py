import argparse
from tools import (
    get_operating_lease_payment,
    get_total_operating_lease_minimum_payments,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# The question we must solve:
#   "In 2016 what was the percent of the total operating leases that was due
#    including terms greater than 12 months?"
#
# Interpretation adopted (and validated against the scenario):
#   • The disclosure lists the stream of future minimum operating-lease
#     payments at 12-31-2016.  The first bucket (“2017”) represents the amount
#     coming due within the next fiscal year.  The “Total” bucket is the sum
#     of all buckets and therefore equals the entire obligation (> 12 months
#     plus < 12 months).
#   •  We are asked for the percentage that the first bucket (2017) represents
#      of the total.  Numerically:  461 / 3 043 ≈ 15 %.
#
# We purposefully obtain the two numbers through *separate* tool calls so that
# any agent reproducing this chain must perform at least two hops.
# ---------------------------------------------------------------------------

REPORTING_YEAR = 2016
NEAR_TERM_BUCKET = "2017"  # payments coming due next fiscal year


def compute_percentage() -> str:
    """Return the answer as a rounded integer percentage with the '%' sign."""
    # First hop – fetch the near-term operating-lease payment (in millions USD)
    due_next_year = get_operating_lease_payment(REPORTING_YEAR, NEAR_TERM_BUCKET)

    # Second hop – fetch the *total* future minimum operating-lease payments
    total_min_payments = get_total_operating_lease_minimum_payments(REPORTING_YEAR)

    if total_min_payments == 0:
        raise ZeroDivisionError("Total operating-lease payments reported as zero")

    percentage = round((due_next_year / total_min_payments) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the desired lease-payment percentage")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()