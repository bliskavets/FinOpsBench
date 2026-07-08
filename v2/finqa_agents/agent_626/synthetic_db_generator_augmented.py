import argparse
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py

This version creates a *richer* relational schema than the minimal generator.
The data model is deliberately normalised and contains additional rows and
columns whose presence is **not** required to solve the task but adds noise so
that an agent must choose the right tool-call sequence.

Schema
------
lease_types
    lease_id    INTEGER  PRIMARY KEY
    name        TEXT     UNIQUE NOT NULL          -- e.g. "operating", "capital"
    description TEXT

periods
    period_id   INTEGER  PRIMARY KEY
    label       TEXT     UNIQUE NOT NULL          -- e.g. "2010", "thereafter"
    seq_num     INTEGER  NOT NULL                -- used for chronological order

commitments
    commitment_id INTEGER PRIMARY KEY
    lease_id      INTEGER NOT NULL  REFERENCES lease_types(lease_id)
    period_id     INTEGER NOT NULL  REFERENCES periods(period_id)
    amount        INTEGER NOT NULL                 -- amount in whole USD

The table is populated with:  
(1) All operating-lease commitments for 2010-2014 **plus** the “thereafter”
    bucket that belongs to that disclosure window.  
(2) Matching data for capital leases and sponsorship/licensing & other (to
    create believable but irrelevant rows).  
(3) A handful of *distractor* operating-lease rows for 2008 and 2009 so that
    an agent can’t simply average every operating-lease row.

The resulting database file is ~20 KB and is saved at the path passed via the
`--output` CLI argument (defaults to `synthetic_finance.db`).
"""

# ---------------------------------------------------------------------------
# Helper data ----------------------------------------------------------------
# ---------------------------------------------------------------------------

OPERATING_LEASE_VALUES: Dict[str, int] = {
    "2010": 25_978,
    "2011": 17_710,
    "2012": 15_358,
    "2013": 10_281,
    "2014": 8_371,
    "thereafter": 22_859,
    # Distractors (outside the 2010-2014 window)
    "2008": 30_500,
    "2009": 28_250,
}

CAPITAL_LEASE_VALUES: Dict[str, int] = {
    "2010": 7_260,
    "2011": 4_455,
    "2012": 3_221,
    "2013": 36_838,
    "2014": 2_014,
    "thereafter": 2_014,
}

SPONSOR_VALUES: Dict[str, int] = {
    "2010": 250_749,
    "2011": 123_982,
    "2012": 89_798,
    "2013": 12_828,
    "2014": 5_627,
    "thereafter": 2_720,
}

ALL_LEASE_CATEGORIES: List[Tuple[str, Dict[str, int]]] = [
    ("operating", OPERATING_LEASE_VALUES),
    ("capital", CAPITAL_LEASE_VALUES),
    ("sponsorship_other", SPONSOR_VALUES),
]

# A stable ordering so that seq_num aligns across categories
PERIOD_ORDER = [
    "2008",
    "2009",
    "2010",
    "2011",
    "2012",
    "2013",
    "2014",
    "thereafter",
]

# ---------------------------------------------------------------------------
# DB creation ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean slate
    cur.executescript(
        """
        DROP TABLE IF EXISTS commitments;
        DROP TABLE IF EXISTS periods;
        DROP TABLE IF EXISTS lease_types;
        """
    )

    # Build schema
    cur.executescript(
        """
        CREATE TABLE lease_types (
            lease_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE periods (
            period_id INTEGER PRIMARY KEY AUTOINCREMENT,
            label     TEXT UNIQUE NOT NULL,
            seq_num   INTEGER NOT NULL
        );

        CREATE TABLE commitments (
            commitment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id      INTEGER NOT NULL REFERENCES lease_types(lease_id),
            period_id     INTEGER NOT NULL REFERENCES periods(period_id),
            amount        INTEGER NOT NULL
        );
        """
    )

    # Populate lease_types
    for lease_name, _ in ALL_LEASE_CATEGORIES:
        cur.execute(
            "INSERT INTO lease_types (name, description) VALUES (?, ?)",
            (lease_name, f"Synthetic data for {lease_name} leases"),
        )

    # Populate periods
    for idx, label in enumerate(PERIOD_ORDER):
        cur.execute(
            "INSERT INTO periods (label, seq_num) VALUES (?, ?)",
            (label, idx),
        )

    # Helper look-ups
    cur.execute("SELECT lease_id, name FROM lease_types")
    lease_id_lookup = {name: lease_id for lease_id, name in cur.fetchall()}

    cur.execute("SELECT period_id, label FROM periods")
    period_id_lookup = {label: pid for pid, label in cur.fetchall()}

    # Commitments
    rows_to_insert = []
    for lease_name, mapping in ALL_LEASE_CATEGORIES:
        lease_id = lease_id_lookup[lease_name]
        for period_label, amount in mapping.items():
            period_id = period_id_lookup[period_label]
            rows_to_insert.append((lease_id, period_id, amount))

    cur.executemany(
        "INSERT INTO commitments (lease_id, period_id, amount) VALUES (?, ?, ?)",
        rows_to_insert,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI -----------------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
