import argparse

from tools_augmented import (
    get_entity_id,
    get_date_id,
    get_cumulative_return_by_ids,
    subtract,
    format_as_percentage,
)

# -----------------------------------------------------------------------------
# correct_plan_augmented.py – reference solution that navigates the *augmented*
# database schema step-by-step, exclusively through the public tools defined in
# tools_augmented.py.  The sequence purposefully follows a multi-hop path that
# an agent might also reproduce:
#   1. Resolve textual names → numeric IDs (two separate calls).
#   2. Retrieve the cumulative-return numbers using the *ID-based* accessor
#      (instead of the convenient one-shot helper).
#   3. Compute the difference with the arithmetic helper.
#   4. Convert the raw float into the exact string representation required by
#      the task statement (two decimals, trailing «%»).
# -----------------------------------------------------------------------------

TARGET_DATE_STR = "12/29/07"
CADENCE_NAME = "cadence design systems inc."
SP500_NAME = "s & p 500"


def compute_answer() -> str:
    """Return the final answer for the task as a percentage string."""

    # 1-a. Obtain numeric identifiers for the two entities.
    cadence_id = get_entity_id(CADENCE_NAME)
    sp500_id = get_entity_id(SP500_NAME)

    # 1-b. Obtain numeric identifier for the target date.
    date_id = get_date_id(TARGET_DATE_STR)

    # 2. Fetch cumulative-return values via the ID-centric tool.
    cadence_val = get_cumulative_return_by_ids(cadence_id, date_id)
    sp500_val = get_cumulative_return_by_ids(sp500_id, date_id)

    # 3. Arithmetic difference (Cadence minus S&P 500).
    diff = subtract(cadence_val, sp500_val)

    # 4. Format as «-43.05%» (exactly two decimals).
    return format_as_percentage(diff, decimals=2)


def main():
    parser = argparse.ArgumentParser(description="Compute Cadence vs S&P 500 TSR difference using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer text file")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
