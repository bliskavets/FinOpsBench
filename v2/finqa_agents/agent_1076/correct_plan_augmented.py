import argparse
from typing import List
import tools_augmented as tools


def pick_retirement_category(categories: List[str]) -> str:
    """Select the category most likely to contain the 401(k) plan."""
    # Prefer an explicit "retirement" category if present; otherwise fall back to first.
    for cat in categories:
        if "retire" in cat.lower():
            return cat
    return sorted(categories)[0]


def select_401k_plan(plan_names: List[str]) -> str:
    """Pick the first plan whose name seems to reference a 401(k)."""
    candidates = [p for p in plan_names if "401" in p.lower()]
    if not candidates:
        raise RuntimeError("Could not locate a 401(k) benefit plan in retirement category.")
    return sorted(candidates)[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer string")
    args = parser.parse_args()

    # 1. Discover categories and pick the one for retirement-type plans.
    categories = tools.list_benefit_plan_categories()
    category = pick_retirement_category(categories)

    # 2. From that category, list all plans and select the 401(k) plan.
    retirement_plans = tools.get_plans_by_category(category)
    plan_name = select_401k_plan(retirement_plans)

    # 3. Confirm that a contribution metric exists (not strictly necessary but nice sanity check).
    available_metrics = tools.list_metrics_for_plan(plan_name)
    if "contribution" not in available_metrics:
        raise RuntimeError(f"Plan '{plan_name}' lacks contribution metric – cannot proceed.")

    # 4. Resolve internal ID and pull contribution expenses for 2006 & 2007.
    plan_id = tools.get_plan_id(plan_name)
    expense_2007 = tools.get_plan_expense_by_id(plan_id, fiscal_year=2007, metric="contribution")
    expense_2006 = tools.get_plan_expense_by_id(plan_id, fiscal_year=2006, metric="contribution")

    # 5. Compute percentage change and format answer.
    pct_change = tools.compute_percentage_change(expense_2007, expense_2006)
    answer = tools.format_percentage(pct_change)

    # 6. Persist answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()