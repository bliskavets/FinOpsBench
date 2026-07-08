import argparse
from typing import List, Dict

from tools_augmented import (
    search_benefit_plan,
    compute_payment_change,
)


def _pick_exact_plan(plans: List[Dict[str, str]], exact_name: str) -> int:
    """Return *plan_id* whose *plan_name* matches *exact_name* (case-insensitive).

    Raises
    ------
    ValueError
        If no matching plan can be found.
    """
    for item in plans:
        if item["plan_name"].lower() == exact_name.lower():
            return item["plan_id"]
    raise ValueError(f"Plan '{exact_name}' not found among search results.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Discover the benefit plan we are interested in using a *search* tool.
    target_plan_name = "qualified defined benefit pension plans"
    candidate_plans = search_benefit_plan("qualified defined benefit")

    # 2. From the search results, pick the exact plan to get its primary key.
    plan_id = _pick_exact_plan(candidate_plans, target_plan_name)

    # 3. Compute the change in expected payments between 2016 and 2017.
    change = compute_payment_change(plan_id, 2016, 2017)
    if change is None:
        raise ValueError("Missing payment data – computation returned None.")

    # 4. Persist the answer.
    with open(args.output, "w") as fh:
        fh.write(str(change))


if __name__ == "__main__":
    main()
