import argparse
from typing import List

# High-level tools built on top of the *augmented* DB schema
from tools_augmented import (
    list_relevant_contractual_obligation_categories,
    sum_payments_across_categories,
)

# ---------------------------------------------------------------------------
# Helper logic (exactly the reasoning steps an agent is expected to perform)
# ---------------------------------------------------------------------------


def compute_percentage() -> str:
    """Compute the ratio (as a percentage) of *payments due in <1 year* to the
    *overall total* across all contractual-obligation categories that are
    flagged as **relevant** in the augmented database.

    The computation purposefully relies ONLY on the public tools defined in
    `tools_augmented.py`, mirroring the path that an autonomous agent must
    discover and follow.
    """

    # 1. Fetch the *official* list of categories.  This step already filters
    #    out the distractor rows inserted in the augmented DB.
    categories: List[str] = list_relevant_contractual_obligation_categories()

    # 2. Aggregate the figures we need via the higher-level summation helper.
    payments_lt1y = sum_payments_across_categories(
        categories, "Payments due in less than 1 year"
    )

    payments_total = sum_payments_across_categories(
        categories, "Total payments across all periods"
    )

    # Basic sanity check – defensive programming.  These should never be None
    # (or zero for *total*) with the provided DB, but we guard against rogue
    # mutations that could otherwise raise a ZeroDivisionError.
    if payments_lt1y is None or payments_total in (None, 0):
        raise RuntimeError("Unexpected missing data while computing percentage")

    # 3. Percentage calculation + formatting (one decimal place + % sign).
    percentage = payments_lt1y / payments_total * 100.0
    return f"{percentage:.1f}%"


# ---------------------------------------------------------------------------
# CLI entry-point (mimics the structure of the non-augmented correct_plan.py)
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
