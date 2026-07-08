import argparse
from typing import List

from tools import list_plan_types, get_payment_amount, get_total_payments_between


TARGET_PLAN_KEYWORDS = (
    "qualified", "defined", "benefit", "pension"
)


def _choose_target_plan(plans: List[str]) -> str:
    """Return the plan name that contains *all* target keywords (case-insensitive)."""
    for name in plans:
        low = name.lower()
        if all(kw in low for kw in TARGET_PLAN_KEYWORDS):
            return name
    raise RuntimeError("Unable to locate the qualified defined benefit pension plan in the DB.")


def compute_ratio() -> float:
    """Compute the ratio required by the question using the public tools API."""
    # 1) Discover available plan names (simulates the first hop the agent must do)
    plans = list_plan_types()
    target_plan = _choose_target_plan(plans)

    # 2) Fetch the 2018 amount for that plan (second hop)
    amount_2018 = get_payment_amount(target_plan, "2018")
    if amount_2018 is None:
        raise ValueError("Missing 2018 payment data for the target plan.")

    # 3) Obtain the aggregate amount for years 2023-2027 inclusive (third hop).
    #    We purposefully go through the generic range helper instead of asking
    #    for the exact label so that the path is more general / multi-step.
    amount_post_2023 = get_total_payments_between(target_plan, 2023, 2027)
    if amount_post_2023 == 0:
        raise ValueError("No payments found for years after 2023.")

    ratio = amount_post_2023 / amount_2018
    return round(ratio, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested ratio using the defined tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_ratio()
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()