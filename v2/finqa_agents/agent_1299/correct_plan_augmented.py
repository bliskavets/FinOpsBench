import argparse
import os
from pathlib import Path

# 1️⃣  Ensure the augmented database exists *with* the expected schema.
# -------------------------------------------------------------------
#   Running the DB generator here makes the script self-contained: it
#   will regenerate the augmented DB if it is missing **or** if an
#   older (non-augmented) version happens to be present.  This guards
#   against the “no such table” runtime error encountered previously.
# -------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database as _create_augmented_db

DB_PATH = "synthetic_finance.db"  # Must stay in sync with tools_augmented.py

if not os.path.exists(DB_PATH):
    # No DB at all → create a fresh augmented one.
    _create_augmented_db(DB_PATH)
else:
    # A database file exists – but it might be the *simple* schema generated
    # by the non-augmented generator.  The quickest reliable check is to look
    # for a table that only the augmented schema defines (e.g. commitment_categories).
    import sqlite3

    needs_upgrade = False
    try:
        with sqlite3.connect(DB_PATH) as _conn:
            _cur = _conn.cursor()
            _cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='commitment_categories';")
            if _cur.fetchone() is None:
                # Table absent ⇒ simple schema ⇒ regenerate full augmented DB.
                needs_upgrade = True
    except sqlite3.DatabaseError:
        # Corrupt / invalid file ⇒ recreate.
        needs_upgrade = True

    if needs_upgrade:
        _create_augmented_db(DB_PATH)

# 2️⃣  Import the augmented toolset (safe after DB availability is guaranteed)
# -------------------------------------------------------------------------
from tools_augmented import (
    list_commitment_categories,
    get_explicit_total_amount,
    aggregate_amount_across_years,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# Helper – discover the exact label for “other purchase commitments”
# ---------------------------------------------------------------------------

def _pick_target_category() -> str:
    """Return the canonical DB label that matches *other purchase commitments* (case-insensitive)."""
    for name in list_commitment_categories():
        if name.lower().startswith("other purchase commitments"):
            return name
    raise RuntimeError("Required category 'other purchase commitments' not found in DB.")


# ---------------------------------------------------------------------------
# Main execution path
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of other purchase commitments using the augmented DB & toolset.",
    )
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # Step 1 – Identify category label ------------------------------------------------
    target_category = _pick_target_category()

    # Step 2 – Obtain overall total (denominator) --------------------------------------
    overall_total = get_explicit_total_amount("total")  # 345.0

    # Step 3 – Aggregate the amounts for the target category across year buckets -------
    other_total = aggregate_amount_across_years(target_category, include_later=True)

    # Step 4 – Convert ratio to human-readable percentage ------------------------------
    answer = calculate_percentage(other_total, overall_total)

    # Step 5 – Persist answer ----------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
