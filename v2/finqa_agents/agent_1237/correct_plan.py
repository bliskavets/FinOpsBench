#!/usr/bin/env python3
"""
correct_plan.py

Reference implementation that demonstrates how an *ideal* agent could solve the
question, *using only the public tools exposed in tools.py* (i.e.
`list_reorganization_items` and `get_reorganization_amount`).

Question to answer:
    "what is the ratio of the professional fees to the other fees?"

High-level reasoning steps encoded below:
    1. Discover which reorganisation items are available (tool: list_reorganization_items).
    2. Identify the two relevant labels – "professional fees" and "other" –
       in a *case-insensitive* manner.
    3. Retrieve their corresponding dollar amounts (tool: get_reorganization_amount).
    4. Compute the ratio professional_fees / other_fees.
    5. Round to one decimal place (because the official answer provided by the
       dataset is 1.2).
    6. Write the result to the file supplied via the --output CLI argument.

The script purposefully avoids any direct SQL or DB access – everything goes
through the sanctioned helper tools so that the very same sequence could be
replicated by an LLM agent.
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional

# ---------------------------------------------------------------------------
# Import the public tools.  We intentionally use explicit names instead of a
# wildcard import to keep the namespace clean and clear.
# ---------------------------------------------------------------------------
from tools import list_reorganization_items, get_reorganization_amount


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _find_label(target: str, available_labels: list[str]) -> Optional[str]:
    """Return the exact label from `available_labels` matching `target` case-insensitively.

    This replicates what an agent might do after discovering the available
    items via `list_reorganization_items()`.
    """
    target_norm = target.strip().lower()
    for lbl in available_labels:
        if lbl.strip().lower() == target_norm:
            return lbl  # return the canonical spelling as stored in the DB
    return None


# ---------------------------------------------------------------------------
# Main solution logic
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the desired ratio via the approved tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Discover what items exist.
    labels = list_reorganization_items()

    # 2. Locate the required row names.
    prof_label = _find_label("professional fees", labels)
    other_label = _find_label("other", labels)

    if prof_label is None or other_label is None:
        print("Required labels not found in the synthetic DB.", file=sys.stderr)
        sys.exit(1)

    # 3. Retrieve the numeric amounts.
    prof_amount = get_reorganization_amount(prof_label)
    other_amount = get_reorganization_amount(other_label)

    if prof_amount is None or other_amount is None:
        print("Unable to retrieve required amounts from the synthetic DB.", file=sys.stderr)
        sys.exit(1)

    # 4. Compute the ratio.
    ratio = prof_amount / other_amount

    # 5. Round to one decimal place.
    ratio_rounded = round(ratio, 1)

    # 6. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(ratio_rounded))


if __name__ == "__main__":
    main()
