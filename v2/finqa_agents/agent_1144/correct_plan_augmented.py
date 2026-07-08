import argparse

from tools_augmented import (
    list_available_plans,
    find_plan_id,
    get_total_plan_expense,
    compute_percentage_change,
)


TARGET_PLAN_KEYWORD = "stock compensation"  # substring expected to identify the correct plan


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentual increase in total compensation expense under the stock plan (2015 ➜ 2016) using the *augmented* tool layer."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # (1) Identify the relevant plan.  We search for a plan whose name
    #     contains the substring "stock compensation" (case-insensitive).
    # ------------------------------------------------------------------
    plan_id = find_plan_id(TARGET_PLAN_KEYWORD)
    if plan_id is None:
        # As a fallback (should not happen), list plans for debugging.
        available = ", ".join(list_available_plans())
        raise RuntimeError(f"Could not locate target plan. Plans available: {available}")

    # ------------------------------------------------------------------
    # (2) Fetch the *total* expense (in millions) for 2015 and 2016.
    # ------------------------------------------------------------------
    expense_2015 = get_total_plan_expense(plan_id, 2015)
    expense_2016 = get_total_plan_expense(plan_id, 2016)

    # ------------------------------------------------------------------
    # (3) Compute the percentual increase from 2015 → 2016.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(expense_2015, expense_2016, decimals=2)

    # ------------------------------------------------------------------
    # (4) Persist the answer for evaluation.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
