"""correct_plan_augmented.py
-----------------------------------------------------------------------
Deterministic reference implementation that answers the question:

    "What percent of the total number of shares purchased in the fourth
     quarter of 2007 was attested to UPC by employees to pay stock option
     exercise prices?"

The script relies EXCLUSIVELY on the high-level helpers defined in
`tools_augmented.py` and therefore mirrors the multi-hop reasoning path
that an autonomous agent is expected to reproduce:

1. Translate the quarter label ("Q4 2007") into an explicit date range.
2. Aggregate share-repurchase activity in that date window to obtain the
   denominator.
3. Enumerate and sum all employee-attested share events for the quarter to
   obtain the numerator.
4. Compute the percentage with one decimal place and write it to the file
   specified via `--output`.
-----------------------------------------------------------------------"""
from __future__ import annotations

import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import ONLY the augmented tool layer – no raw SQL in this reference path.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_date_range,
    get_total_shares_repurchased,
    list_employee_attested_events,
    sum_attested_shares,
)

###############################################################################
# Core deterministic logic
###############################################################################

DEFAULT_QUARTER_LABEL = "Q4 2007"


def compute_percentage(quarter_label: str = DEFAULT_QUARTER_LABEL) -> str:
    """Return the requested percentage as a string with one decimal place."""

    # Step 1 – translate symbolic quarter into concrete dates
    start_date, end_date = get_quarter_date_range(quarter_label)

    # Step 2 – denominator: total shares bought in the quarter
    total_shares_purchased = get_total_shares_repurchased(start_date, end_date)

    # Step 3 – numerator: total employee-attested shares in the quarter
    events = list_employee_attested_events(quarter_label)
    employee_attested_shares = sum_attested_shares(events)

    # Step 4 – percentage calculation (one decimal place)
    pct = employee_attested_shares / total_shares_purchased * 100
    return f"{pct:.1f}%"


###############################################################################
# CLI wrapper – writes the answer to the path given via --output
###############################################################################

def main(output_path: Path) -> None:
    answer = compute_percentage()
    output_path.write_text(answer, encoding="utf-8")


def entrypoint() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percent of Q4-2007 share repurchases that were attested by employees."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    main(Path(args.output))


if __name__ == "__main__":
    entrypoint()