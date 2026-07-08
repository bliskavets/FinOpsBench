import argparse
from tools import (
    list_available_plans,
    get_non_vested_balance,
    get_reserved_shares,
    compute_percentage,
)

TARGET_DATE = "2006-12-31"


def pick_performance_incentive_plan() -> str:
    """Return the exact plan name that includes the words 'Restricted Stock'.

    The synthetic DB may contain multiple plans; for this exercise we
    programmatically pick the one that relates to restricted stock by a
    simple substring match.  If multiple matches are found, we take the
    first.  If none are found, we simply take the first available plan
    (the environment guarantees at least one plan exists).
    """
    plans = list_available_plans()
    if not plans:
        raise RuntimeError("No plans are available in the database – cannot proceed.")

    # Prefer the plan whose name mentions "Restricted Stock" (case-insensitive)
    restricted_plans = [p for p in plans if "restricted stock" in p.lower()]
    return restricted_plans[0] if restricted_plans else plans[0]


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of non-vested restricted stock vs. reserved shares.")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # Identify the relevant plan in the database
    plan_name = pick_performance_incentive_plan()

    # Retrieve the needed numerical inputs via the abstracted tools
    non_vested = get_non_vested_balance(plan_name, TARGET_DATE)
    reserved = get_reserved_shares(plan_name, TARGET_DATE)

    # Compute the desired percentage with one decimal place precision
    answer = compute_percentage(non_vested, reserved, precision=1)

    # Persist the answer for downstream evaluation
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()