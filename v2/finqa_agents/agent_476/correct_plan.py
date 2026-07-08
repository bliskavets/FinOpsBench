import argparse

from tools import get_lease_payment_amount, get_total_future_minimum_payments

"""
correct_plan.py
----------------
This script contains the *reference* solution that uses ONLY the public
tools exposed in tools.py to answer the question:

    "As of December 31 2012 what was the percent of the schedule of future
    minimum lease payments for non-cancelable real property operating as part
    of the total?"

The high-level reasoning steps are:
1. Retrieve the 2012 lease-payment amount (in thousands) via the dedicated
   abstraction `get_lease_payment_amount`.
2. Retrieve the grand-total future minimum payments (in thousands) via the
   abstraction `get_total_future_minimum_payments`.
3. Compute the ratio (step-1 / step-2) and express it as a percentage rounded
   to a single decimal place, matching typical 10-K disclosure format.

No hidden hard-coding of the answer is performed—everything is derived through
the tools that in turn read from the synthetic database.
"""

def compute_percentage_for_2012() -> str:
    """Return the percentage string (e.g., "12.4%") for the 2012 bucket."""
    amount_2012 = get_lease_payment_amount("2012")
    total_amount = get_total_future_minimum_payments()

    if total_amount == 0:
        raise ValueError("Total future minimum payments is zero, cannot compute percentage.")

    percentage = (amount_2012 / total_amount) * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the requested percentage using the abstracted tools and write it to a file."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage_for_2012()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also print to stdout for convenience when running manually.
    print(answer)


if __name__ == "__main__":
    main()
