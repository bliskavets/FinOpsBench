import argparse
from typing import List

from tools_augmented import (
    list_stock_plan_names,
    get_plan_id_by_name,
    list_years_with_grants,
    get_shares_granted,
)


def compute_average(values: List[int]) -> float:
    """Compute arithmetic mean of a list of integers (non-empty)."""
    return sum(values) / len(values)


def find_target_plan() -> int:
    """Identify the numeric plan_id for the plan that matches the wording of
    the 2000 incentive stock plan.  The function does *not* assume the id or
    ordering ahead of time – it discovers the mapping via the exposed tools.
    """
    for name in list_stock_plan_names():
        if "2000" in name and "Incentive" in name and "Stock Plan" in name:
            plan_id = get_plan_id_by_name(name)
            if plan_id is not None:
                return plan_id
    raise RuntimeError("Unable to locate the 2000 Incentive Stock Plan in tool data.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # Step 1: determine the relevant stock-compensation plan
    plan_id = find_target_plan()

    # Step 2: discover which fiscal years between 2002-2004 have share-grant data
    years = list_years_with_grants(plan_id, 2002, 2004)

    # Step 3: retrieve the shares granted for each of those years
    grants = []
    for y in years:
        shares = get_shares_granted(plan_id, y)
        if shares is not None:
            grants.append(shares)

    if not grants:
        raise RuntimeError("No share-grant data found for 2002-2004.")

    # Step 4: compute the average and format to one decimal place
    answer = f"{compute_average(grants):.1f}"

    # Step 5: persist the answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()