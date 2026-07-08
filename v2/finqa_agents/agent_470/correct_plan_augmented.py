import argparse
import os
import sqlite3
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Import the *augmented* tools (these rely on the richer DB schema).
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_annual_segment_breakdown,
    sum_values,
    compute_percent_change,
)

# We also import the augmented DB generator so we can (re-)create the DB on-the-fly
# if the required tables are missing.
import synthetic_db_generator_augmented as db_generator

DB_PATH = "synthetic_finance.db"  #  Same default used by generator & tools
COMPANY_NAME = "Illumina, Inc."

# ---------------------------------------------------------------------------
# Helper – ensure the **augmented** database exists *and* contains the tables
# we need.  If anything is missing we (re)generate the DB in-process.
# ---------------------------------------------------------------------------

def _database_has_augmented_schema(db_path: str) -> bool:
    """Return True iff the given SQLite file contains the augmented schema."""
    if not Path(db_path).exists():
        return False
    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='income_statement_items';"
            )
            return cur.fetchone() is not None
    except sqlite3.Error:
        # Any SQLite error implies the file is invalid / corrupt for our needs.
        return False


def _ensure_augmented_database(db_path: str = DB_PATH) -> None:
    """Create (or recreate) the augmented DB so that queries will succeed."""
    if _database_has_augmented_schema(db_path):
        return  # All good.

    # Either the DB is missing or has the minimal schema.  Re-generate.
    if Path(db_path).exists():
        Path(db_path).unlink()  # Remove stale file so generator starts fresh.

    # The generator's `main()` uses argparse; emulate the CLI call by temporarily
    # patching `sys.argv` so it receives our desired `--output` argument.
    argv_backup = sys.argv[:]
    try:
        sys.argv = [
            "synthetic_db_generator_augmented.py",
            "--output",
            db_path,
        ]
        db_generator.main()
    finally:
        sys.argv = argv_backup

# ---------------------------------------------------------------------------
# Domain-specific helpers
# ---------------------------------------------------------------------------

def annual_total_revenue(company: str, year: int) -> float:
    """Fetch *segment* revenues for a fiscal year and return the total."""
    segments = get_annual_segment_breakdown(company, year)
    return sum_values(list(segments.values()))

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (docstring style not enforced here)
    """Compute Illumina's revenue growth from 2005 → 2006 and write the answer."""

    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute Illumina revenue growth 2005→2006"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1️⃣  Make sure the database (with augmented schema) is ready.
    _ensure_augmented_database(DB_PATH)

    # 2️⃣  Retrieve annual revenues for 2005 & 2006 (sum of segments).
    revenue_2005 = annual_total_revenue(COMPANY_NAME, 2005)
    revenue_2006 = annual_total_revenue(COMPANY_NAME, 2006)

    # 3️⃣  Calculate percent growth (rounded to one decimal place).
    growth_pct = compute_percent_change(revenue_2006, revenue_2005, precision=1)
    answer = f"{growth_pct}%"  # e.g. "45.3%"

    # 4️⃣  Persist answer for the evaluator.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
