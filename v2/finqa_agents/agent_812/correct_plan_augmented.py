"""correct_plan_augmented.py
---------------------------------------------------------------------
Compute the answer to the sample question *using the AUGMENTED DB/tools*.

The previous revision failed when the augmented database had not yet been
created (or the wrong – minimal – schema was present).  This version now

1. **Ensures** that a valid *augmented* database is present; if not, it
   programmatically invokes `synthetic_db_generator_augmented.main()` to
   build it.
2. Re-uses the high-level helper functions from *tools_augmented.py* to
   retrieve the redemption amount and fair-value balance, then computes
   the percentage.

It still returns the answer as a plain string such as `"48.9%"`.
"""
from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Generate / validate the augmented DB first                                 
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"


def _augmented_db_exists() -> bool:
    """Quick sanity-check: does *funds* table exist in the DB?"""
    if not Path(DB_PATH).exists():
        return False
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='funds';"
            )
            return cur.fetchone() is not None
    except sqlite3.DatabaseError:
        # Corrupted / incompatible file – treat as non-existent
        return False


def _ensure_augmented_db() -> None:
    """Create the augmented DB if it isn't already present & valid."""
    if _augmented_db_exists():
        return  # ready to go

    # Lazily import *and* execute the generator.  The generator's `main()` has
    # no required CLI args, so we can call it straight away.
    import synthetic_db_generator_augmented as gen

    gen.main()  # will (re-)create synthetic_finance.db in augmented form


# ---------------------------------------------------------------------------
# Now import the high-level tool functions                                   
# ---------------------------------------------------------------------------
_ensure_augmented_db()

from tools_augmented import (  # noqa: E402  – after DB is ensured
    list_fund_names_by_type,
    get_fund_latest_redemption,
    convert_billion_to_million,
    get_fund_fair_value_million,
)

# ---------------------------------------------------------------------------
# Core logic                                                                 
# ---------------------------------------------------------------------------
REPORT_DATE = "2012-12-31"  # Date of the remaining-funds balance
TARGET_YEAR = 2012          # FY in which the redemption occurred


def _pick_target_fund() -> str:
    """Select the hedge fund that both redeemed in *TARGET_YEAR* and has a
    holding on *REPORT_DATE*.  Return its **name**.
    """
    for fname in list_fund_names_by_type("hedge"):
        latest = get_fund_latest_redemption(fname)
        if not latest or latest["year_end"] != TARGET_YEAR:
            continue
        if get_fund_fair_value_million(fname, REPORT_DATE) is None:
            continue
        return fname

    raise ValueError("No hedge fund satisfies the selection criteria.")


def compute_percentage() -> str:
    """Return the desired percentage formatted with one decimal place."""
    fund_name = _pick_target_fund()

    redemption = get_fund_latest_redemption(fund_name)
    if redemption is None:
        raise ValueError(f"Redemption data missing for {fund_name}")

    redeemed_mil = convert_billion_to_million(redemption["amount_billion"])

    remaining_mil = get_fund_fair_value_million(fund_name, REPORT_DATE)
    if remaining_mil is None:
        raise ValueError(f"Holding data missing for {fund_name} on {REPORT_DATE}")

    pct = redeemed_mil / remaining_mil * 100
    return f"{pct:.1f}%"


# ---------------------------------------------------------------------------
# CLI wrapper                                                                 
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Compute the correct answer using augmented DB & tools")
    parser.add_argument("--output", required=True, help="Path to file where the answer string will be written")
    args = parser.parse_args()

    answer = compute_percentage()
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
