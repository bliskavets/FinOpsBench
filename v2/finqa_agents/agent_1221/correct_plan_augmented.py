#!/usr/bin/env python3
"""correct_plan_augmented.py  –  *fixed* reference implementation
------------------------------------------------------------------
This revised version adds **self-healing** logic: if the augmented
SQLite database has not been generated yet *or* if it is an outdated
version that does not contain the required `periods` rows, we
re-generate the DB in-process using the helpers contained in
``synthetic_db_generator_augmented.py``.  Afterwards we proceed with
exactly the same multi-hop computation as before.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import NoReturn

# ---------------------------------------------------------------------------
# Local imports – tools & (re-)generator helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_period_id_by_exact_name,
    get_shares_purchased_by_period_id,
    calculate_percentage,
)

# We *intentionally* access the DB path constant exported by tools_augmented
from tools_augmented import _DB_PATH  # type: ignore

# We lazily import the generator only when a regeneration is required so that
# the normal, happy path remains lightweight.
import synthetic_db_generator_augmented as dbgen  # noqa: E402  – after sys.path settled

# ---------------------------------------------------------------------------
# DB self-healing helpers
# ---------------------------------------------------------------------------

def _regenerate_database() -> None:
    """Completely rebuild the augmented SQLite database in the current folder."""

    # Ensure parent directory exists (important when running in isolated envs)
    Path(_DB_PATH).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Create a fresh connection so that we can call the generator's helpers
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        dbgen.create_schema(conn)
        dbgen.populate_base_data(conn)
        # A little extra realism – decoy years (identical to generator's CLI)
        dbgen.populate_decoy_data(conn, years=[2009, 2011])
    finally:
        conn.close()


def _ensure_database_contains_required_rows() -> None:
    """Validate that the DB contains the specific rows we need; rebuild if not."""
    try:
        # Quick existence test – will raise ``ValueError`` if the row is
        # missing which is the case when the DB has not been generated yet or
        # if an outdated schema/file is present.
        find_period_id_by_exact_name("october 2010")
        find_period_id_by_exact_name("total fourth quarter 2010")
    except Exception:
        # Anything from sqlite3 operational errors to our own ValueError means
        # the DB is unusable; nuke & pave.
        _regenerate_database()


# ---------------------------------------------------------------------------
# Core deterministic plan (unchanged apart from self-healing call)
# ---------------------------------------------------------------------------

def compute_answer() -> str:
    """Carry out the multi-step computation and return the percentage string."""

    # Make sure the underlying DB is present & up-to-date ------------------
    _ensure_database_contains_required_rows()

    # 1️⃣  Resolve period names → primary-key ids.
    october_pid = find_period_id_by_exact_name("october 2010")
    q4_pid      = find_period_id_by_exact_name("total fourth quarter 2010")

    # 2️⃣  Fetch numeric data.
    october_shares   = get_shares_purchased_by_period_id(october_pid)
    q4_total_shares  = get_shares_purchased_by_period_id(q4_pid)

    # 3️⃣  Compute proportion (one decimal place + "%").
    return calculate_percentage(october_shares, q4_total_shares, decimals=1)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> NoReturn:  # noqa: D401
    parser = argparse.ArgumentParser(
        description=(
            "Reference solver for the augmented synthetic finance environment – "
            "computes what percentage of the Q4-2010 share repurchases took "
            "place in October 2010 (self-healing DB)."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written",
    )
    args = parser.parse_args()

    answer = compute_answer()

    # Persist so that the grading harness can ingest it -------------------
    Path(args.output).write_text(answer)

    # Exit cleanly ---------------------------------------------------------
    return None  # type: ignore[return-value]


if __name__ == "__main__":
    main()
