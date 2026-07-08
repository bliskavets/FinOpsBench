import argparse

from tools_augmented import (
    list_plans,
    get_plan_id_by_name,
    get_metric_id_by_name,
    list_years_for_plan_metric,
    fetch_metric_amount,
    compute_percentage_change,
)


# ---------------------------------------------------------------------------
# Helper / reasoning routine
# ---------------------------------------------------------------------------

def derive_answer() -> str:
    """Compute the percentage change in 401(k) contribution expense (2005 → 2006).

    We purposefully take multiple discovery hops through the augmented schema:
      1. Enumerate all plans and pick the one that represents the 401(k) program.
      2. Resolve the internal *plan_id* and *metric_id* (for contribution_expense).
      3. Verify that both fiscal years of interest are present.
      4. Fetch the raw monetary figures directly from the generic metric accessor.
      5. Feed those figures into the maths helper to obtain a nicely formatted
         percentage change string (rounded to the nearest integer).
    """

    # --- Step 1: discover the plan name -----------------------------------
    plans = list_plans()
    plan_401k_candidates = [p for p in plans if "401(k" in p]
    if not plan_401k_candidates:
        raise ValueError("Could not locate the 401(k) plan in the database.")
    plan_name = plan_401k_candidates[0]  # there should be exactly one

    # --- Step 2: resolve internal IDs -------------------------------------
    plan_id = get_plan_id_by_name(plan_name)
    metric_id = get_metric_id_by_name("contribution_expense")

    # --- Step 3: make sure the relevant years are in the DB ---------------
    years_available = list_years_for_plan_metric(plan_id, metric_id)
    if 2005 not in years_available or 2006 not in years_available:
        raise ValueError("Required fiscal years not present for contribution_expense metric.")

    # --- Step 4: fetch the monetary amounts -------------------------------
    expense_2005 = fetch_metric_amount(plan_id, metric_id, 2005)
    expense_2006 = fetch_metric_amount(plan_id, metric_id, 2006)

    # --- Step 5: compute the % change -------------------------------------
    answer = compute_percentage_change(expense_2006, expense_2005)
    return answer


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the % change in 401(k) contribution expense between 2005 and 2006 using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    result = derive_answer()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(result)


if __name__ == "__main__":
    main()
