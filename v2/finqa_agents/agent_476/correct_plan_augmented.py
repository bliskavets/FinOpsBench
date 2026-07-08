import argparse

from tools_augmented import (
    get_period_id,
    get_amount_thousands,
)

"""
correct_plan_augmented.py
=========================
Reference solution for the *augmented* environment.

Goal (same as original task):
    "As of December 31 2012 what was the percent of the schedule of future
     minimum lease payments for non-cancelable real property *operating* as
     part of the total?"

Available abstractions come from tools_augmented.py.  To intentionally require
multiple hops we do *not* rely on the convenience wrapper `get_total_by_category`.
Instead we:

1. Resolve the period-label "2012" → period_id.
2. Resolve the period-label "total future minimum lease payments" → period_id.
3. Fetch the amounts for *operating* category for both period IDs.
4. Compute percentage (amount_2012 / total_amount) × 100 rounded to one decimal.

No hard-coded constants are used; everything is read from the synthetic DB via
those abstractions.
"""

OPERATING_CATEGORY = "operating"
TOTAL_LABEL = "total future minimum lease payments"
TARGET_LABEL = "2012"


def compute_target_percentage() -> str:
    """Compute the requested percentage as a formatted string, e.g. "12.4%"."""
    # Step 1 & 2: translate labels to period IDs
    period_2012_id = get_period_id(TARGET_LABEL)
    total_period_id = get_period_id(TOTAL_LABEL)

    # Step 3: fetch monetary amounts (in thousands) for the operating category
    amount_2012 = get_amount_thousands(period_2012_id, OPERATING_CATEGORY)
    total_amount = get_amount_thousands(total_period_id, OPERATING_CATEGORY)

    if total_amount == 0:
        raise ValueError("Total future minimum payments is zero; cannot compute percentage.")

    # Step 4: compute percentage and format
    percentage = (amount_2012 / total_amount) * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the lease-payment percentage for 2012 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_target_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Print for manual runs
    print(answer)


if __name__ == "__main__":
    main()
