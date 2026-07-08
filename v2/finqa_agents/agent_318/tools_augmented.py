import sqlite3
from typing import List, Optional, Tuple

"""
Tools – Augmented version
=========================
These utilities are the *only* sanctioned interface through which an agent may
interact with the enriched SQLite database produced by
`synthetic_db_generator_augmented.py`.

The database now follows a fully-normalised star-schema design:
    commitment_types  (id PK, name UNIQUE)
    year_buckets      (id PK, label UNIQUE, start_year, end_year)
    commitments       (id PK, commitment_type_id FK, year_bucket_id FK, amount_musd)

To obtain the numeric figure behind a (commitment type, year bucket) pair an
agent must therefore perform several hops:
   1. Discover available commitment types / year buckets.
   2. Resolve human-readable labels to their surrogate keys (IDs).
   3. Retrieve the monetary amount via the junction table.

Some helpers that aggregate or otherwise transform information are also
exposed.  They are *not* required to answer the target question but serve as
plausible distractors.
"""

###############################################################################
# Low-level DB helper
###############################################################################

DB_PATH = "synthetic_finance.db"  # default file name written by the generator


def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    return sqlite3.connect(db_path)

###############################################################################
# Discovery helpers (dimension tables)
###############################################################################

def list_all_commitment_type_names(*, db_path: str = DB_PATH) -> List[str]:
    """Return every commitment type name present in the database (alphabetical)."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM commitment_types ORDER BY name ASC")
        rows = [r[0] for r in cur.fetchall()]
    return rows


def resolve_commitment_type_id(name: str, *, db_path: str = DB_PATH) -> Optional[int]:
    """Translate a human-readable commitment *name* into its integer surrogate key.

    The comparison is case-insensitive.  Returns `None` if the name does not
    exist in the dimension table.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
              FROM commitment_types
             WHERE LOWER(name) = LOWER(?)
            """,
            (name,),
        )
        row = cur.fetchone()
    return None if row is None else int(row[0])


def list_all_year_bucket_labels(*, db_path: str = DB_PATH) -> List[str]:
    """Enumerate every `label` value from the `year_buckets` table (chronological order)."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        # For ordering, sort by start_year when available, fall back to label.
        cur.execute(
            """
            SELECT label
              FROM year_buckets
             ORDER BY COALESCE(start_year, 9999), label
            """
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


def resolve_year_bucket_id(label: str, *, db_path: str = DB_PATH) -> Optional[int]:
    """Translate a bucket *label* (e.g., "2019", "thereafter") into its integer ID."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
              FROM year_buckets
             WHERE LOWER(label) = LOWER(?)
            """,
            (label,),
        )
        row = cur.fetchone()
    return None if row is None else int(row[0])

###############################################################################
# Fact-table accessors
###############################################################################

def fetch_commitment_amount_by_ids(
    commitment_type_id: int, year_bucket_id: int, *, db_path: str = DB_PATH
) -> Optional[float]:
    """Low-level accessor returning *amount_musd* for the provided foreign keys."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_musd
              FROM commitments
             WHERE commitment_type_id = ?
               AND year_bucket_id     = ?
            """,
            (commitment_type_id, year_bucket_id),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

###############################################################################
# Higher-level / convenience helpers (some are distractors)
###############################################################################

def get_total_amount_for_commitment_type(name: str, *, db_path: str = DB_PATH) -> Optional[float]:
    """Return the *sum* of all year buckets for a given commitment type.

    Equivalent to the figure stored in the `total` bucket but calculated via
    aggregation.  Serves as an alternative path or a potential distractor.
    """
    c_id = resolve_commitment_type_id(name, db_path=db_path)
    if c_id is None:
        return None
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_musd)
              FROM commitments
             WHERE commitment_type_id = ?
            """,
            (c_id,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_commitment_amount(name: str, label: str, *, db_path: str = DB_PATH) -> Optional[float]:
    """One-shot helper combining ID resolution + fact retrieval in one go.

    Although convenient, relying solely on this bypasses the normalised journey
    and may thus deprive an agent of intermediate reasoning signals.  Included
    mainly to widen the search space; the optimal plan need not use it.
    """
    c_id = resolve_commitment_type_id(name, db_path=db_path)
    y_id = resolve_year_bucket_id(label, db_path=db_path)
    if c_id is None or y_id is None:
        return None
    return fetch_commitment_amount_by_ids(c_id, y_id, db_path=db_path)

###############################################################################
# Fun / decoy endpoints (not required for the solution)
###############################################################################

def get_random_finance_quote() -> str:
    """Return a random motivational finance quote (purely decorative)."""
    import random

    QUOTES = [
        "Risk comes from not knowing what you're doing. – Warren Buffett",
        "In investing, what is comfortable is rarely profitable. – Robert Arnott",
        "Know what you own, and know why you own it. – Peter Lynch",
        "The stock market is a device for transferring money from the impatient to the patient. – Warren Buffett",
    ]
    return random.choice(QUOTES)