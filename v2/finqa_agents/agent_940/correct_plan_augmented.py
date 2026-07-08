import argparse
from tools_augmented import (
    find_plan_ids_by_keyword,
    get_metric_value,
    compute_issued_portion,
)

# ----------------------------------------------------------------------------
# Helper utilities
# ----------------------------------------------------------------------------

APPROVED_KEY_PHRASE = "approved by security holders"
NOT_APPROVED_PHRASE = "not approved by security holders"  # keep lower-case for LIKE search


def _locate_correct_plan_id() -> int:
    """Return the *plan_id* that corresponds to the plan category
    "equity compensation plans approved by security holders" (and *not* the
    misleading category that contains the word "NOT").
    """

    # All plan_ids that contain the generic approved-phrase (this will include
    # both the *real* category and the distractor that begins with "NOT ...").
    ids_with_approved = set(find_plan_ids_by_keyword(APPROVED_KEY_PHRASE))
    if not ids_with_approved:
        raise RuntimeError("No plan ids matched the approved-by-security-holders phrase.")

    # Explicitly locate the distractor category IDs so we can exclude them.
    ids_with_not = set(find_plan_ids_by_keyword(NOT_APPROVED_PHRASE))

    candidate_ids = ids_with_approved - ids_with_not
    if len(candidate_ids) != 1:
        raise RuntimeError(
            "Unable to uniquely identify the correct plan_id (candidates: %s)" % list(candidate_ids)
        )
    return next(iter(candidate_ids))


def _fetch_counts(plan_id: int):
    """Return (issued, remaining) integer tuple for the specified plan_id."""
    issued = get_metric_value(plan_id, "issued")
    remaining = get_metric_value(plan_id, "remaining")
    if issued is None or remaining is None:
        raise ValueError(f"Missing issued/remaining metrics for plan_id {plan_id}")
    return int(issued), int(remaining)


# ----------------------------------------------------------------------------
# Main – compute the answer in terms of percentage string (e.g. "29.1%")
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of securities already issued for the plan approved by security holders using the augmented tool set.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Identify the correct plan_id while avoiding the distractor.
    plan_id = _locate_correct_plan_id()

    # 2️⃣  Retrieve numeric metrics.
    issued, remaining = _fetch_counts(plan_id)

    # 3️⃣  Perform the percentage calculation via the provided helper.
    answer = compute_issued_portion(issued, remaining)

    # 4️⃣  Persist the result so the evaluation harness can verify it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
