"""correct_plan.py

Compute the answer to the question
    "In 2018 what was the net discretionary company contribution after the
    participant forfeitures?"

The script purposefully relies **only** on the high-level tools exposed in
`tools.py`.  By combining (at least) two tool calls—one to obtain the gross
contribution and one for the participant forfeitures—it reconstructs the net
figure that management actually funded in 2018.

The final answer is written to the path provided via `--output` so that the
file can be compared against an agent’s result during evaluation.
"""

from __future__ import annotations

import argparse
from pathlib import Path

# Import the abstractions that sit on top of the SQLite database
from tools import (
    get_discretionary_company_contribution,
    get_participant_forfeitures,
)

# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def compute_net_discretionary_contribution(year: int = 2018) -> float:
    """Return the **net** discretionary company contribution for *year*.

    Net = discretionary contribution – participant forfeitures.
    """

    contribution = get_discretionary_company_contribution(year)
    forfeitures = get_participant_forfeitures(year)

    return contribution - forfeitures


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    net_amount = compute_net_discretionary_contribution(2018)

    # One-decimal formatting (numbers are disclosed in millions, tenths
    # precision).  Strip trailing zeros so "0.90" ➝ "0.9".
    answer_str = f"{net_amount:.1f}".rstrip("0").rstrip(".")

    Path(output_path).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Derive the 2018 net discretionary company contribution using the provided tools."
        )
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    main(args.output)
