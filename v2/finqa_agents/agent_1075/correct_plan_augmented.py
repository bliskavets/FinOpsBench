import argparse
import os
from tools_augmented import (
    list_companies,
    get_rental_expense_breakdown,
    compute_sum,
    compute_percentage_change,
)


def main():  # noqa: D401 – simple CLI entry-point
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in LKQ's *total* rental expense "
            "from 2006 to 2007 using the fine-grained (augmented) tools."
        )
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Verify the target company is present.
    # ------------------------------------------------------------------
    companies = {c.lower() for c in list_companies()}
    if "lkq" not in companies:
        raise RuntimeError("Database does not contain the LKQ company record – cannot proceed.")

    # ------------------------------------------------------------------
    # 2️⃣  Fetch *breakdown* per category for each target year.
    # ------------------------------------------------------------------
    breakdown_2006 = get_rental_expense_breakdown("LKQ", 2006)
    breakdown_2007 = get_rental_expense_breakdown("LKQ", 2007)

    # ------------------------------------------------------------------
    # 3️⃣  Sum across categories so we get *totals* by year.
    # ------------------------------------------------------------------
    total_2006 = compute_sum(list(breakdown_2006.values()))
    total_2007 = compute_sum(list(breakdown_2007.values()))

    # ------------------------------------------------------------------
    # 4️⃣  Compute year-over-year percentage change.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(total_2006, total_2007, as_string=True)

    # ------------------------------------------------------------------
    # 5️⃣  Persist the answer for the grading harness.
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
