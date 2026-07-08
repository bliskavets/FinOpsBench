import argparse

from tools_augmented import (
    get_entity_id,
    get_date_id,
    get_cumulative_return_value_by_ids,
    percentage_change,
)

# -----------------------------------------------------------------------------
# correct_plan_augmented.py
# -----------------------------------------------------------------------------
# Deterministic (non-agent) solution that follows the *augmented* tool chain.
# It mirrors the reasoning path an agent is expected to discover in the richer
# environment built at step-5.
# -----------------------------------------------------------------------------

TARGET_ENTITY = "united parcel service inc ."
START_DATE = "12/31/2010"
END_DATE = "12/31/2015"


def compute_answer() -> str:
    """Compute the five-year cumulative-return percentage for the target entity."""
    # 1. Translate human-readable identifiers into internal IDs.
    ent_id = get_entity_id(TARGET_ENTITY)
    start_date_id = get_date_id(START_DATE)
    end_date_id = get_date_id(END_DATE)

    # 2. Retrieve the raw cumulative-return index values using those IDs.
    start_val = get_cumulative_return_value_by_ids(ent_id, start_date_id)
    end_val = get_cumulative_return_value_by_ids(ent_id, end_date_id)

    # 3. Convert the pair of values into a percentage formatted for display.
    return percentage_change(start_val, end_val, precision=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
