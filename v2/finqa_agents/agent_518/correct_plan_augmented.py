import argparse
from tools_augmented import (
    search_plan_aliases,
    list_liability_groups,
    get_liability_entries_in_group,
)


TARGET_TAGS = {"acquisition_date", "2008-12-31"}


def discover_bfi_plan_id() -> int:
    """Find the *unique* plan_id for the BFI post-retirement healthcare plan.

    The official name is long, so rely on an *alias* search that contains the
    convenient keyword "bfi".  Because we seeded only one such alias in the
    augmented DB, the first match is safe to take.
    """
    matches = search_plan_aliases("bfi")
    if not matches:
        raise RuntimeError("Could not locate plan via alias search for 'bfi'.")

    # Each row is (plan_id, alias).  Choose the first (deterministic because
    # SQL query in tools orders by plan_id).
    plan_id, _alias = matches[0]
    return plan_id


def collect_relevant_liabilities(plan_id: int) -> float:
    """Navigate the two-layer liability structure and sum ONLY the figures
    tied to our two reference tags (acquisition_date and 2008-12-31).
    """
    total = 0.0

    # Step 1. Enumerate all groups for the plan.
    groups = list_liability_groups(plan_id)
    for group_id, _desc in groups:
        # Step 2. Retrieve every entry inside that group.
        entries = get_liability_entries_in_group(group_id)
        for entry in entries:
            tag = entry["reference_tag"]
            amt = entry["amount_mil"]
            if tag in TARGET_TAGS:
                total += amt

    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    plan_id = discover_bfi_plan_id()
    total_millions = collect_relevant_liabilities(plan_id)

    # Format like "2.5" (no superfluous trailing zeros)
    answer = f"{total_millions:g}"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()