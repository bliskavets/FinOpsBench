import argparse
from typing import List, Tuple

# Import the augmented toolbox
from tools_augmented import (
    search_plans,
    list_period_labels,
    get_payment_period_amount,
)


###############################################################################
# correct_plan_augmented.py                                                   #
# --------------------------------------------------------------------------- #
# A deterministic, *no-agent* implementation of the reasoning chain that an   #
# LLM agent is expected to discover by itself when operating only with the    #
# tools exposed in tools_augmented.py.                                        #
#                                                                             #
# The goal is to answer the question:                                         #
#    "At December 31, 2010, what was the ratio of the anticipated benefit     #
#     payments from the plan in future for 2015 to 2016-2020?"                #
#                                                                             #
# The database contains one relevant plan whose name includes the word        #
# "Retirement".  The payments we need sit in the *payment_periods* table      #
# behind the labels "2015" and "2016-2020".  Everything below simply          #
# reproduces—step by step—the path an agent could follow with the available   #
# tools.                                                                      #
###############################################################################


def _choose_relevant_plan() -> Tuple[int, str]:
    """Locate the plan that holds the payment data we care about."""

    # Strategy: search plans containing the keyword "retirement" (case-insensitive)
    candidates: List[Tuple[int, str]] = search_plans("retirement")
    if not candidates:
        raise RuntimeError("No plan containing the keyword 'retirement' found – DB inconsistent.")

    # If several candidates are returned, look for the *exact* plan name.  Otherwise
    # just pick the first one (deterministic because SQL ordered by plan_id).
    for plan_id, name in candidates:
        if name.lower().startswith("retirement benefit plan"):
            return plan_id, name

    # Fallback to the first candidate
    return candidates[0]


def _find_required_labels(plan_id: int) -> Tuple[str, str]:
    """Ensure the needed labels exist for the selected plan and return them."""
    labels = list_period_labels(plan_id)
    if "2015" not in labels or "2016-2020" not in labels:
        raise RuntimeError(
            f"Plan {plan_id} does not expose both required labels – DB inconsistent."
        )
    return "2015", "2016-2020"


def compute_ratio(plan_id: int, label_year: str, label_range: str) -> float:
    """Fetch the payments for the two labels and return their ratio (range / year)."""
    amount_year = get_payment_period_amount(plan_id, label_year)
    amount_range = get_payment_period_amount(plan_id, label_range)
    if amount_year == 0:
        raise ZeroDivisionError("Payment for single year is zero – cannot compute ratio.")
    return amount_range / amount_year


def format_answer(ratio: float) -> str:
    """Format the ratio with up to two decimals, trimming trailing zeros."""
    txt = f"{ratio:.2f}"
    return txt.rstrip("0").rstrip(".") if "." in txt else txt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1. Identify the relevant plan
    plan_id, _ = _choose_relevant_plan()

    # 2. Confirm the needed period labels exist
    label_2015, label_2016_2020 = _find_required_labels(plan_id)

    # 3. Compute the ratio (multi-year bucket divided by 2015 amount)
    ratio = compute_ratio(plan_id, label_2015, label_2016_2020)

    # 4. Nicely format and persist the answer
    answer_str = format_answer(ratio)
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
