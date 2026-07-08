import argparse
import os
import sqlite3
from typing import Dict

"""
synthetic_db_generator_augmented.py (FIXED VERSION)
===================================================
This script **extends** the *initial* sqlite database created by
`synthetic_db_generator.py` **or** generates the whole augmented database
from scratch when no prior DB exists.

Main fix vs. the previous buggy version:
---------------------------------------
If the `acquisitions` table already exists **and** does *not* yet have the
`acquisition_date` column (because it was created by the *initial* DB
builder), we now add that column via `ALTER TABLE` before we attempt to
insert rows that reference it.  This prevents the `sqlite3.OperationalError`
observed earlier:
    "table acquisitions has no column named acquisition_date"

Schema (augmented)
==================
1. acquisitions
   - id               INTEGER PK
   - company_name     TEXT UNIQUE NOT NULL
   - goodwill_amount  INTEGER   -- may be NULL in augmented version
   - acquisition_date TEXT      -- ISO date, **added** if missing

2. reporting_units
   - id            INTEGER PK
   - unit_name     TEXT UNIQUE NOT NULL
   - segment_name  TEXT

3. goodwill_allocations
   - id               INTEGER PK
   - acquisition_id   INTEGER  FK -> acquisitions(id)
   - reporting_unit_id INTEGER  FK -> reporting_units(id)
   - amount           INTEGER   -- goodwill (in $ millions) allocated to the unit
"""

###############################################################################
# Helper utilities
###############################################################################

def _table_exists(cur: sqlite3.Cursor, table_name: str) -> bool:
    cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,)
    )
    return cur.fetchone() is not None


def _column_exists(cur: sqlite3.Cursor, table_name: str, column_name: str) -> bool:
    cur.execute(f"PRAGMA table_info({table_name})")
    return any(row[1] == column_name for row in cur.fetchall())

###############################################################################
# Core DB-building logic
###############################################################################

def build_database(db_path: str) -> None:
    """Create **or** upgrade the sqlite database located at *db_path*."""

    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # 1️⃣  Ensure the *acquisitions* table exists and contains the new
        #     'acquisition_date' column.
        # ------------------------------------------------------------------
        if not _table_exists(cur, "acquisitions"):
            # Fresh DB – create the full augmented table at once
            cur.execute(
                """
                CREATE TABLE acquisitions (
                    id               INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name     TEXT UNIQUE NOT NULL,
                    goodwill_amount  INTEGER,
                    acquisition_date TEXT
                )
                """
            )
        else:
            # Legacy table may miss the new column → add it when necessary
            if not _column_exists(cur, "acquisitions", "acquisition_date"):
                cur.execute("ALTER TABLE acquisitions ADD COLUMN acquisition_date TEXT")

        # ------------------------------------------------------------------
        # 2️⃣  Create *reporting_units* if not present
        # ------------------------------------------------------------------
        if not _table_exists(cur, "reporting_units"):
            cur.execute(
                """
                CREATE TABLE reporting_units (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    unit_name    TEXT UNIQUE NOT NULL,
                    segment_name TEXT
                )
                """
            )

        # ------------------------------------------------------------------
        # 3️⃣  Create *goodwill_allocations* if not present
        # ------------------------------------------------------------------
        if not _table_exists(cur, "goodwill_allocations"):
            cur.execute(
                """
                CREATE TABLE goodwill_allocations (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    acquisition_id    INTEGER NOT NULL,
                    reporting_unit_id INTEGER NOT NULL,
                    amount            INTEGER NOT NULL,
                    FOREIGN KEY (acquisition_id)    REFERENCES acquisitions(id),
                    FOREIGN KEY (reporting_unit_id) REFERENCES reporting_units(id)
                )
                """
            )
            # Helpful index for speed (safe even on fresh creation)
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_goodwill_acq ON goodwill_allocations(acquisition_id)"
            )

        # ------------------------------------------------------------------
        # 4️⃣  Populate REPORTING UNITS (insert-ignore keeps idempotency)
        # ------------------------------------------------------------------
        reporting_units = [
            ("Arconic Fastening Systems and Rings", "Engineered Products and Solutions"),  # AFSR
            ("Arconic Forgings and Extrusions", "Engineered Products and Solutions"),      # AFE
            ("Arconic Power and Propulsion", "Engineered Products and Solutions"),        # APP
            (
                "Arconic Titanium and Engineered Products",
                "Engineered Products and Solutions",
            ),  # ATEP
            (
                "Arconic Building & Construction",
                "Transportation and Construction Solutions",
            ),
            ("Arconic Wheels International", "Transportation and Construction Solutions"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO reporting_units (unit_name, segment_name) VALUES (?, ?)",
            reporting_units,
        )

        # Fetch mapping *unit_name → id*
        cur.execute("SELECT id, unit_name FROM reporting_units")
        unit_name_to_id: Dict[str, int] = {name: uid for uid, name in cur.fetchall()}

        # ------------------------------------------------------------------
        # 5️⃣  Populate ACQUISITIONS  (company_name, acquisition_date)
        # ------------------------------------------------------------------
        acquisitions = [
            ("Firth Rixson", "2014-11-01"),
            ("RTI", "2015-07-01"),
            ("Tital", "2015-03-15"),
            # Decoy / noise acquisitions
            ("Kappa Industrial", "2013-02-15"),
            ("Sigma Components", "2012-08-22"),
            ("Omega Solutions", "2016-12-09"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO acquisitions (company_name, acquisition_date) VALUES (?, ?)",
            acquisitions,
        )

        # Fetch mapping *company_name → id*
        cur.execute("SELECT id, company_name FROM acquisitions")
        acq_name_to_id: Dict[str, int] = {name: aid for aid, name in cur.fetchall()}

        # ------------------------------------------------------------------
        # 6️⃣  Populate GOODWILL ALLOCATIONS (only insert if not yet present)
        # ------------------------------------------------------------------
        allocations = [
            # Firth Rixson (total 1,801) split over two units
            (acq_name_to_id["Firth Rixson"], unit_name_to_id["Arconic Fastening Systems and Rings"], 1000),
            (acq_name_to_id["Firth Rixson"], unit_name_to_id["Arconic Forgings and Extrusions"], 801),

            # RTI (total 298)
            (acq_name_to_id["RTI"], unit_name_to_id["Arconic Titanium and Engineered Products"], 298),

            # Tital (noise – not needed for answer)
            (acq_name_to_id["Tital"], unit_name_to_id["Arconic Power and Propulsion"], 117),

            # Additional noise allocations
            (acq_name_to_id["Kappa Industrial"], unit_name_to_id["Arconic Building & Construction"], 250),
            (acq_name_to_id["Sigma Components"], unit_name_to_id["Arconic Wheels International"], 430),
            (acq_name_to_id["Omega Solutions"], unit_name_to_id["Arconic Fastening Systems and Rings"], 123),
            (acq_name_to_id["Omega Solutions"], unit_name_to_id["Arconic Forgings and Extrusions"], 77),
        ]

        # To keep idempotency we only insert rows that don't already exist.
        # We'll use a tiny helper: try insert, ignore on conflict (SQLite ≥3.24
        # supports UPSERT).  For maximal compatibility we use a SELECT-based
        # check instead.
        for acq_id, unit_id, amt in allocations:
            cur.execute(
                """
                SELECT 1 FROM goodwill_allocations
                WHERE acquisition_id = ? AND reporting_unit_id = ? AND amount = ?
                """,
                (acq_id, unit_id, amt),
            )
            if cur.fetchone() is None:
                cur.execute(
                    "INSERT INTO goodwill_allocations (acquisition_id, reporting_unit_id, amount) VALUES (?, ?, ?)",
                    (acq_id, unit_id, amt),
                )

        conn.commit()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate (or upgrade to) the augmented synthetic finance DB for the goodwill task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database is ready at: {args.output}")


if __name__ == "__main__":
    main()
