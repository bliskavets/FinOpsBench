import argparse
import re
from pathlib import Path

# Import the public tools that the agent will also have access to.
from tools import (
    list_unrecognized_tax_benefit_snapshots,
    get_snapshot_amount,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Helper – pick the first description that matches a regex (case-insensitive)
# ---------------------------------------------------------------------------

def _find_description(pattern: str, snapshots):
    """Return the *exact* description string from *snapshots* whose text
    satisfies the supplied regular-expression *pattern* (case insensitive).
    Raises ValueError if no such snapshot exists.
    """
    prog = re.compile(pattern, flags=re.IGNORECASE)
    for snap in snapshots:
        if prog.search(snap["description"]):
            return snap["description"]
    raise ValueError(f"No snapshot description matching pattern: {pattern!r}")


# ---------------------------------------------------------------------------
# main() – orchestrates the multi-hop retrieval of the answer
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that computes the % change in gross unrecognised tax benefits for 2012 using only the public tools."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # 1) Discover all balance snapshots that exist in the DB (first tool call)
    snapshots = list_unrecognized_tax_benefit_snapshots()

    # 2) Pick the 2011 year-end and 2012 year-end balances from the discovered list
    desc_2011 = _find_description(r"balance\s+at\s+september\s+30\s+2011", snapshots)
    desc_2012 = _find_description(r"balance\s+at\s+september\s+28\s+2012", snapshots)

    # 3) Retrieve the numeric amounts for each description (second & third tool call)
    amount_2011 = get_snapshot_amount(desc_2011)
    amount_2012 = get_snapshot_amount(desc_2012)

    # 4) Compute the percentage change (fourth tool call)
    answer = compute_percentage_change(amount_2011, amount_2012, rounding="nearest")

    # 5) Persist the answer for the evaluator
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
