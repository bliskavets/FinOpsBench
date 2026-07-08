import argparse
from tools import search_plan_by_keyword, get_liabilities_by_plan_id


def compute_total_liabilities(plan_keyword: str) -> float:
    """Find the plan that matches *plan_keyword* and sum all its liabilities."""
    # 1. Discover the plan_id via fuzzy keyword search.
    matches = search_plan_by_keyword(plan_keyword)
    if not matches:
        raise ValueError(f"No plan found that contains keyword '{plan_keyword}'.")

    # When several plans match, pick the first (deterministic because of ORDER BY)
    plan_id, _plan_name = matches[0]

    # 2. Retrieve every liability entry recorded for that plan.
    liability_records = get_liabilities_by_plan_id(plan_id)
    if not liability_records:
        raise ValueError(f"No liability records found for plan_id={plan_id}.")

    # 3. Sum the liability amounts (already stored in millions of dollars).
    total_millions = sum(rec["amount_mil"] for rec in liability_records)
    return total_millions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # We know from the scenario description that the relevant plan name contains
    # the keyword "BFI" ("BFI Post-Retirement Healthcare Plan").
    total_liabilities = compute_total_liabilities("bfi")

    # Format without trailing zeros (e.g., 2.5 rather than 2.50)
    answer = f"{total_liabilities:g}"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()