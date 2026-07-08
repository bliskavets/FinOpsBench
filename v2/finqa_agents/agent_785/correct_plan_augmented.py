import argparse
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# BEFORE we import any tool that opens the SQLite file in *read-only* mode we
# must guarantee that the database actually exists **and** contains the Apple
# Inc. records.  In some execution environments the augmented DB may not have
# been generated yet (or an earlier, incompatible version might be present).
# To make the reference implementation fully self-contained we proactively
# invoke the generator when the expected data is missing.
# ---------------------------------------------------------------------------

def _ensure_augmented_db(db_path: str = "synthetic_finance.db") -> None:
    """Create/overwrite the augmented DB so it definitely contains Apple data."""
    # Lazy-import here so we don’t pay the cost unless needed and to avoid a
    # heavy import at module import time (helps with test discovery etc.).
    from importlib import import_module

    # If DB does *not* exist, generate from scratch.
    regenerate = not Path(db_path).exists()

    # If file exists we still need to confirm Apple Inc. is present.  We do a
    # lightweight check that *companies* table has the row; if the check fails
    # we regenerate which will DROP & re-create all tables.
    if not regenerate:
        import sqlite3

        try:
            with sqlite3.connect(db_path) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT 1 FROM companies WHERE lower(company_name) = lower(?) LIMIT 1;",
                    ("Apple Inc.",),
                )
                row = cur.fetchone()
                regenerate = row is None
        except sqlite3.DatabaseError:
            # Corrupt or incompatible DB – safer to rebuild.
            regenerate = True

    if regenerate:
        gen = import_module("synthetic_db_generator_augmented")

        # Simulate CLI call: synthetic_db_generator_augmented --output <db_path>
        original_argv = sys.argv
        try:
            sys.argv = ["synthetic_db_generator_augmented.py", "--output", db_path]
            gen.main()
        finally:
            sys.argv = original_argv


# Ensure DB is ready *before* importing the read-only tools module.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# Now it’s safe to pull in the augmented toolset which opens the DB in RO mode
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_first_and_last_years,
    get_shareholder_return,
)


def compute_cumulative_change(company_name: str) -> int:
    """Δ = value(last year) – value(first year) for the supplied company."""
    cid = get_company_id(company_name)
    if cid is None:
        raise ValueError(f"Company '{company_name}' not found after regeneration step.")

    first_year, last_year = get_first_and_last_years(cid)
    first_val = get_shareholder_return(cid, first_year)
    last_val = get_shareholder_return(cid, last_year)
    return last_val - first_val


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Apple Inc. cumulative change using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_cumulative_change("Apple Inc.")

    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(str(answer))


if __name__ == "__main__":
    main()
