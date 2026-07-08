#!/usr/bin/env python3
"""
correct_plan.py
---------------
Uses the public "tools" abstraction layer to answer the question:

For pension expense, does a .5% (0.5 %) decrease in discount rate have a
greater impact than a .5% (0.5 %) decrease in expected long-term return on
assets?

The script purposefully relies **only** on the exported helper functions from
``tools.py``.  It demonstrates the sequence of calls that a capable agent
would have to perform:

1. Discover the textual identifiers of the available assumption changes by
   calling ``list_assumption_changes``.
2. Retrieve the numeric impacts for the two assumption changes of interest via
   ``get_impact_for_assumption``.  The discovery step ensures the exact
   database keys are used (no hard-coding of strings other than robust
   substrings for matching).
3. Compare the two impacts with ``compare_values``.
4. Translate the comparison result into the required "yes" / "no" answer.

The final answer is written to the path supplied via ``--output``.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from tools import (
    list_assumption_changes,
    get_impact_for_assumption,
    compare_values,
)

# ---------------------------------------------------------------------------
# Helper logic (kept minimal, no business knowledge hard-coded)
# ---------------------------------------------------------------------------

DR_SUBSTR = "decrease in discount rate"
LR_SUBSTR = "decrease in expected long-term return on assets"


def _pick_unique_match(candidates: List[str], substr: str) -> str:
    """Return the single element that contains *substr* (case-insensitive).

    Raises a ValueError if zero or multiple matches are found.  This is purely
    defensive: in the curated synthetic database we expect a unique mapping.
    """

    matches = [c for c in candidates if substr.lower() in c.lower()]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one description containing '{substr}', found {matches}"
        )
    return matches[0]


# ---------------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # 1. Discover all assumption change descriptors available in the DB.
    all_changes = list_assumption_changes()

    # 2. Identify the exact DB keys for the two rows we are interested in.
    dr_desc = _pick_unique_match(all_changes, DR_SUBSTR)
    lr_desc = _pick_unique_match(all_changes, LR_SUBSTR)

    # 3. Fetch their numeric impacts (in millions USD).
    dr_impact = get_impact_for_assumption(dr_desc)
    lr_impact = get_impact_for_assumption(lr_desc)

    # 4. Compare using the provided helper.
    comparison = compare_values(dr_impact, lr_impact)  # "greater" | "equal" | "less"

    # 5. Map to the yes/no answer expected by the original question wording.
    answer = "yes" if comparison == "greater" else "no"

    # 6. Persist the result for downstream evaluation.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
