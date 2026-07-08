import argparse
from tools import (
    list_capital_adjustments,
    get_adjustment_amount,
    sum_numbers,
)

# Descriptions of the two specific Basel adjustments that the question refers to.
TARGET_DESCRIPTIONS = {
    "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
    "add back of basel i deductions",
}

def find_relevant_adjustment_ids():
    """Identify the database *id* values for the two target adjustments."""
    adjustments_meta = list_capital_adjustments()
    relevant_ids = [
        item["id"]
        for item in adjustments_meta
        if item["description"].strip().lower() in TARGET_DESCRIPTIONS
    ]

    if len(relevant_ids) != 2:
        raise ValueError(
            "Could not locate exactly two relevant adjustments in the database. "
            f"Found IDs: {relevant_ids}"
        )
    return relevant_ids


def compute_decline():
    """Core logic: retrieve amounts, sum them and return the total decline."""
    ids = find_relevant_adjustment_ids()
    amounts = [get_adjustment_amount(adjustment_id) for adjustment_id in ids]
    total_decline = sum_numbers(amounts)
    return total_decline


def main():
    parser = argparse.ArgumentParser(description="Compute Tier-1 capital decline absent Basel adjustments (correct plan).")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_decline()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
