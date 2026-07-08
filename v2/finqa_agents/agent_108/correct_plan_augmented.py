import argparse

from tools_augmented import (
    list_plan_ids,
    aggregate_issued_across_plans,
    aggregate_remaining_across_plans,
)


def compute_portion_issued_for_approved() -> float:
    """Return the percentage of authorised securities that have already been
    issued for *approved* equity-compensation plans.

    The calculation intentionally proceeds through several tool calls so that a
    potential agent must perform a non-trivial reasoning chain:

    1. Discover which plan IDs correspond to approved plans (tool 1).
    2. Aggregate how many securities have been issued across those plans (tool 2).
    3. Aggregate how many remain authorised but un-issued (tool 3).
    4. Perform arithmetic to determine the issued-portion percentage.
    """

    # 1. Identify all approved plan IDs.
    approved_plan_ids = list_plan_ids(only_approved=True)
    if not approved_plan_ids:
        raise ValueError("Database contains no approved plans – cannot compute metric")

    # 2. Sum issued securities across those approved plans.
    total_issued = aggregate_issued_across_plans(approved_plan_ids)

    # 3. Sum remaining authorised securities for the same plans.
    total_remaining = aggregate_remaining_across_plans(approved_plan_ids)

    # 4. Compute the portion already issued.
    total_authorised = total_issued + total_remaining
    if total_authorised == 0:
        raise ZeroDivisionError("Total authorised securities cannot be zero.")

    percentage_issued = 100 * total_issued / total_authorised
    return percentage_issued


def main():
    parser = argparse.ArgumentParser(
        description="Compute what portion of securities approved by shareholders are already issued (augmented DB)"
    )
    parser.add_argument("--output", required=True, help="Path to file for writing the final answer")
    args = parser.parse_args()

    pct = compute_portion_issued_for_approved()
    answer_str = f"{pct:.1f}%"  # single-decimal formatting per disclosure style

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()