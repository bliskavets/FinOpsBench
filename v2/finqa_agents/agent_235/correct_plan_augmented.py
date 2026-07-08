"""Reference implementation for the *augmented* synthetic
environment.  The script demonstrates – in plain Python and **only via the
high-level helper tools exposed in `tools_augmented.py`** – how to derive the
answer to the prompt:

    "How much has the balance changed from 2013 to 2015?"

The database schema now stores *opening* balances and *intra-year* movements
separately.  Therefore, to obtain the **ending** balance for a fiscal year we
must:

    ending = beginning_balance + Σ(yearly movements)

Once we have the ending balances for 2013 and 2015, their difference is
converted into the human-readable phrase required by the question.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    get_beginning_valuation_allowance_balance,
    get_total_valuation_allowance_movements,
    craft_change_phrase,
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ending_balance(year: int) -> int:
    """Return the *ending* valuation-allowance balance for *year*.

    ending = opening + sum(movements)
    """
    opening = get_beginning_valuation_allowance_balance(year)
    movements_total = get_total_valuation_allowance_movements(year)
    return opening + movements_total


def _compute_change(start_year: int, end_year: int) -> str:
    """Return formatted change phrase between *start_year* and *end_year*."""
    start_ending = _ending_balance(start_year)
    end_ending = _ending_balance(end_year)
    delta = end_ending - start_ending
    return craft_change_phrase(delta)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to file where the answer is written"
    )
    args = parser.parse_args()

    answer = _compute_change(2013, 2015)
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
