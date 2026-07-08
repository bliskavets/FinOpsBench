import argparse
from tools_augmented import (
    list_compensation_plans,
    get_opening_non_vested_balance,
    get_yearly_event_total,
    get_reserved_shares,
    compute_percentage,
)

TARGET_YEAR = 2006
TARGET_DATE = "2006-12-31"


def select_restricted_stock_plan() -> str:
    """Pick the plan that appears to be the *restricted-stock* plan.

    The augmented DB contains several plans.  We heuristically choose the one
    whose name includes the phrase "Restricted Stock" (case-insensitive).  If
    no such plan exists we simply return the first plan in alphabetical order
    (the environment guarantees at least one plan exists).
    """
    plans = list_compensation_plans()
    if not plans:
        raise RuntimeError("No compensation plans found in the database.")

    restricted = [p for p in plans if "restricted stock" in p.lower()]
    return restricted[0] if restricted else plans[0]


def compute_closing_non_vested(plan_name: str) -> int:
    """Derive the non-vested balance at 31-Dec-2006 by aggregating events."""
    opening = get_opening_non_vested_balance(plan_name, TARGET_YEAR)

    grants = get_yearly_event_total(plan_name, TARGET_YEAR, "grant")
    vests = get_yearly_event_total(plan_name, TARGET_YEAR, "vest")
    forfeits = get_yearly_event_total(plan_name, TARGET_YEAR, "forfeit")

    closing = opening + grants - vests - forfeits
    if closing < 0:
        raise ValueError("Computed negative non-vested balance – check event data.")
    return closing


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % of non-vested restricted stock (31-Dec-2006) vs. shares reserved under the plan."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1. Decide which plan to analyse
    plan_name = select_restricted_stock_plan()

    # 2. Derive the closing non-vested balance for 2006
    non_vested_closing = compute_closing_non_vested(plan_name)

    # 3. Fetch the reservation balance as of 31-Dec-2006
    reserved_shares = get_reserved_shares(plan_name, TARGET_DATE)

    # 4. Compute the requested percentage (1 decimal place)
    answer = compute_percentage(non_vested_closing, reserved_shares, precision=1)

    # 5. Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()