import argparse
from typing import List
import tools


def select_401k_plan(plans: List[str]) -> str:
    """Return the most plausible 401(k) plan name from the list of plans.
    We simply look for the token "401" in the plan name (case-insensitive).
    If several candidates exist, we choose the first alphabetically for
    determinism. If none match, we fall back to the first plan in the list.
    """
    candidates = [p for p in plans if "401" in p.lower()]
    if not candidates:
        return sorted(plans)[0]
    return sorted(candidates)[0]


def compute_percentage_change(new: float, old: float) -> float:
    """Standard percentage-change formula."""
    return (new - old) / old * 100.0


def format_percentage(pct: float) -> str:
    """If the percentage is effectively an integer, format without decimals; otherwise with two decimals."""
    if abs(pct - round(pct)) < 1e-9:
        return f"{int(round(pct))}%"
    return f"{pct:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    # 1. Discover available benefit plans.
    plans = tools.list_available_benefit_plans()
    if not plans:
        raise RuntimeError("No benefit plans found in the database – cannot proceed.")

    # 2. Pick the relevant 401(k) plan.
    plan_name = select_401k_plan(plans)

    # 3. Retrieve contribution expenses for 2007 and 2006.
    expense_2007 = tools.get_plan_expense_for_year(plan_name, 2007)
    expense_2006 = tools.get_plan_expense_for_year(plan_name, 2006)

    # 4. Compute percentage change.
    pct_change = compute_percentage_change(expense_2007, expense_2006)
    answer = format_percentage(pct_change)

    # 5. Persist answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
