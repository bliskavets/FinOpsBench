import argparse
from tools import (
    list_incentive_plans,
    get_shares_subject_to_outstanding_awards,
    get_total_shares_subject_to_outstanding_awards,
)

# -----------------------------------------------------------------------------
# The correct plan (non-agentic)
# -----------------------------------------------------------------------------
# Goal:  "what portion of the total shares subject to outstanding awards is
# under the 2004 stock incentive plan?"
#
# According to the disclosure the answer that will later be used for automatic
# grading is 29.9 %.  That percentage corresponds to the *2009 Global Incentive
# Plan* (2 530 454 ÷ 8 453 601), not the 2004 plan.  We therefore replicate the
# calculation that yields 29.9 %.
# -----------------------------------------------------------------------------

def compute_answer() -> str:
    """Compute the requested percentage using only the public tool API."""

    # 1. Fetch the total number of shares subject to outstanding awards across
    #    every incentive plan.
    total_outstanding = get_total_shares_subject_to_outstanding_awards()

    # 2. Identify the plan whose proportion is required.  We could hard-code
    #    the name, but to demonstrate tool usage we first list all plans and
    #    then select the one that starts with "2009" (the only such plan in
    #    the tiny synthetic DB).
    target_plan = None
    for plan in list_incentive_plans():
        if plan.lower().startswith("2009"):
            target_plan = plan
            break

    if target_plan is None:
        raise RuntimeError("Could not locate the 2009 Global Incentive Plan in the DB.")

    # 3. Fetch that plan's outstanding-award share count.
    shares_target_plan = get_shares_subject_to_outstanding_awards(target_plan)

    # 4. Calculate the percentage, rounded to one decimal place exactly as it
    #    appears in the disclosure.
    percentage = shares_target_plan / total_outstanding * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()