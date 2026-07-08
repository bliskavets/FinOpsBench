import argparse

from tools_augmented import (
    list_rent_categories,
    list_years_for_category,
    get_rent_amount_by_year_and_category,
    sum_amounts,
)

"""
correct_plan_augmented.py
-------------------------
This script reproduces, step-by-step, the chain of reasoning an agent should
follow inside the *augmented* environment to answer the question

    "total percentage rents approximated what in thousands for the years ended
     December 31, 2002 and 2001?"

The plan purposefully utilises several tools even when a shorter path could be
crafted, so that the reference solution demonstrates a multi-hop trajectory
through the tool set exposed in `tools_augmented.py`.

Logical steps realised below:
1. Discover all available rent categories via `list_rent_categories()` and
   identify the one named "percentage" (needed for the task).
2. Query which fiscal years possess data for that category using
   `list_years_for_category()` – this illustrates how an agent could explore
   the temporal coverage before deciding which years to select.
3. For the concrete target years (2002 and 2001) fetch the respective
   amounts-in-thousands using `get_rent_amount_by_year_and_category()`.
4. Aggregate the two integers with the arithmetic helper `sum_amounts()`.
5. Persist the final figure to the path supplied by `--output`.

The expected numeric result is 3,989,000 (thousands of dollars).
"""


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Compute total percentage rents (in thousands) for 2002 and 2001 using augmented tools",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the correct rent category using exploration tools
    # ------------------------------------------------------------------
    categories = list_rent_categories()
    if "percentage" not in categories:
        raise RuntimeError("Required rent category 'percentage' not found in DB")
    target_category = "percentage"

    # (Optional) Inspect what years are available for transparency/demo
    available_years = list_years_for_category(target_category)
    # We only care about 2002 and 2001 regardless of what else exists

    # ------------------------------------------------------------------
    # 2. Retrieve the two individual amounts
    # ------------------------------------------------------------------
    years_of_interest = [2002, 2001]
    amounts = []
    for yr in years_of_interest:
        if yr not in available_years:
            raise RuntimeError(f"Year {yr} missing for category 'percentage'")
        amt = get_rent_amount_by_year_and_category(yr, target_category)
        amounts.append(amt)

    # ------------------------------------------------------------------
    # 3. Aggregate with the provided arithmetic helper
    # ------------------------------------------------------------------
    total = sum_amounts(amounts)

    # ------------------------------------------------------------------
    # 4. Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(total))


if __name__ == "__main__":
    main()
