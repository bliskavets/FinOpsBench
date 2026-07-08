import argparse
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Our domain-specific helper layer (tools)
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH,
    get_total_amount_for_category,
    get_buckets_longer_than,
    get_amount_for_category_and_bucket,
    calculate_percentage,
    format_percentage,
)

# We also need the DB-generation helpers to *autonomously* create the database
# in case it is missing when this script is executed in a fresh environment.
try:
    from synthetic_db_generator_augmented import create_schema, populate_reference_data
except ImportError as exc:  # pragma: no cover – should never happen
    raise ImportError("synthetic_db_generator_augmented.py must be importable") from exc

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
TARGET_CATEGORY = "total commercial commitments"
LONG_HORIZON_YEARS = 5  # >5-year definition matches the narrative

# ---------------------------------------------------------------------------
# Helper – Ensure the SQLite DB exists before we query it
# ---------------------------------------------------------------------------

def _ensure_database_exists() -> None:
    """Create and populate the SQLite database *iff* the file is absent.

    Some evaluation harnesses call this reference solution without running the
    DB-generator beforehand. To make the script self-sufficient we lazily build
    the database in such cases.
    """
    db_file = Path(DB_PATH)
    if db_file.exists():
        return  # nothing to do

    # Create DB directory if a nested path is used
    if db_file.parent != Path('.'):
        db_file.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        create_schema(conn)
        populate_reference_data(conn)

# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of total commitments maturing after five years (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 0 – make sure the DB is present
    _ensure_database_exists()

    # Step 1 – determine which buckets correspond to >5 years
    long_buckets = get_buckets_longer_than(LONG_HORIZON_YEARS)

    # Step 2 – aggregate the amounts in those buckets for the target category
    long_dated_amount = sum(
        get_amount_for_category_and_bucket(TARGET_CATEGORY, bucket) for bucket in long_buckets
    )

    # Step 3 – obtain the grand total for the category (bucket = "total")
    total_commitments = get_total_amount_for_category(TARGET_CATEGORY)

    # Guard against corrupted / missing data (should not occur after fix)
    if total_commitments == 0:
        raise RuntimeError("Grand total for commitments row is zero – database likely corrupt.")

    # Step 4 – compute percentage and format per convention
    pct = calculate_percentage(long_dated_amount, total_commitments, decimals=1)
    answer = format_percentage(pct)

    # Persist result for the evaluation harness
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
