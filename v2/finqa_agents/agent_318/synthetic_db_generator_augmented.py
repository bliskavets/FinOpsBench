import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the generator builds a richer – and therefore more
challenging – SQLite database compared to the minimal one produced by the base
`synthetic_db_generator.py`.

Main differences / added complexity
1. **Normalised schema**.  The narrow single-table layout is replaced by a
   3-table, fully normalised schema: `commitment_types`, `year_buckets`, and
   `commitments` (junction table).
2. **Noise / decoys**.  We now populate the database with *all* commitment
   categories that were present in the narrative table – not just the
   "operating leases" line.  This introduces irrelevant rows that can lead an
   unwary agent astray.
3. **Additional metadata**.  The `year_buckets` dimension now stores
   `start_year` and `end_year` fields, enabling more sophisticated (but also
   potentially distracting) temporal reasoning.
4. **Surrogate keys**.  Look-ups now require ID resolution steps instead of
   direct string matching, forcing an agent to chain several tool calls.

The correct answer (37 %) is *still* recoverable – the path is simply longer.
"""

###############################################################################
# Helper functions
###############################################################################

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Wrapper around `executemany` that ensures the cursor is returned."""
    cur.executemany(sql, rows)
    return cur

###############################################################################
# Data definitions taken from the scenario’s contractual-obligations table
###############################################################################

OPERATING_LEASES = [427, 399, 366, 311, 251, 1050, 2804]
CAPITAL_LEASES   = [36,  35,  1,   1,   1,   2014, 74]
LONG_TERM_DEBT   = [46, 145, 79,  56,  37,  1488, 1851]
ENDORSEMENT_CT   = [991, 787, 672, 524, 349, 1381, 4704]
PRODUCT_PURCH    = [3688, 2014, 2014, 2014, 2014, 2014, 3688]
OTHER            = [309, 108, 78,   7,   3,   12,   517]

COMMITMENT_ROWS = [
    ("operating leases", OPERATING_LEASES),
    ("capital leases", CAPITAL_LEASES),
    ("long-term debt", LONG_TERM_DEBT),
    ("endorsement contracts", ENDORSEMENT_CT),
    ("product purchase obligations", PRODUCT_PURCH),
    ("other", OTHER),
]

YEAR_BUCKET_LABELS = [
    ("2015", 2015, 2015),
    ("2016", 2016, 2016),
    ("2017", 2017, 2017),
    ("2018", 2018, 2018),
    ("2019", 2019, 2019),
    ("thereafter", 2020, None),  # open-ended bucket – anything ≥2020
    ("total", None, None),       # aggregate bucket (meta, no concrete span)
]

###############################################################################
# DB-building routine
###############################################################################

def build_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS commitment_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS year_buckets (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            label      TEXT UNIQUE NOT NULL,
            start_year INTEGER,   -- NULL means unbounded below
            end_year   INTEGER    -- NULL means unbounded above
        );

        CREATE TABLE IF NOT EXISTS commitments (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type_id INTEGER NOT NULL REFERENCES commitment_types(id),
            year_bucket_id     INTEGER NOT NULL REFERENCES year_buckets(id),
            amount_musd        REAL     NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Dimension tables
    # ---------------------------------------------------------------------
    # commitment_types
    _exec_many(
        cur,
        "INSERT OR IGNORE INTO commitment_types(name) VALUES(?)",
        [(name,) for name, _ in COMMITMENT_ROWS],
    )

    # year_buckets
    _exec_many(
        cur,
        "INSERT OR IGNORE INTO year_buckets(label, start_year, end_year) VALUES(?,?,?)",
        YEAR_BUCKET_LABELS,
    )

    # Fetch mapping dictionaries (name -> id)
    cur.execute("SELECT id, name FROM commitment_types")
    ct_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, label FROM year_buckets")
    yb_map = {label: yid for yid, label in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Fact table (commitments)
    # ---------------------------------------------------------------------
    rows: List[Tuple[int, int, float]] = []
    for c_name, amounts in COMMITMENT_ROWS:
        c_id = ct_map[c_name]
        for idx, amount in enumerate(amounts):
            label = YEAR_BUCKET_LABELS[idx][0]
            y_id = yb_map[label]
            rows.append((c_id, y_id, float(amount)))

    _exec_many(
        cur,
        "INSERT INTO commitments(commitment_type_id, year_bucket_id, amount_musd) VALUES(?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    build_db(db_path)


if __name__ == "__main__":
    main()
