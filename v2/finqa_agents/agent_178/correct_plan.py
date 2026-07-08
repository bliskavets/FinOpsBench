import argparse

from tools import get_cumulative_return_value, percentage_change

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script implements the *gold* reasoning path (no agent involved) for the
# question:
#   "what was the percentage total cumulative return on investment for united
#    parcel service inc . for the five year period ending 12/31/2015?"
#
# It relies exclusively on the abstractions exposed in tools.py so that future
# agents can arrive at the same answer by composing those very tools.
# -----------------------------------------------------------------------------

TARGET_ENTITY = "united parcel service inc ."  # keep original punctuation / spacing
START_DATE = "12/31/2010"
END_DATE = "12/31/2015"


def compute_answer() -> str:
    """Run the deterministic computation path and return the answer as a string."""
    # 1. Retrieve the cumulative-return index values for the start and end dates.
    start_value = get_cumulative_return_value(TARGET_ENTITY, START_DATE)
    end_value = get_cumulative_return_value(TARGET_ENTITY, END_DATE)

    # 2. Convert those two numbers into a percentage change formatted for display.
    return percentage_change(start_value, end_value, precision=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()

    # Persist the answer so that the evaluation harness can read it later.
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
