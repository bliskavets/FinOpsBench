import argparse
import random
import sqlite3
from datetime import datetime, timedelta

"""
Synthetic Database Generator – Augmented Version (FIXED)
------------------------------------------------------
This script builds a *larger & more granular* SQLite database made of
multiple related tables so that retrieving the answer requires at least one
join.

The previous version crashed when an *old* database already containing a
column `shares_issued` (NOT-NULL) inside the `acquisitions` table was
present.  Because `CREATE TABLE IF NOT EXISTS` keeps the prior schema
intact, the later INSERT—omitting that column—violated the NOT-NULL
constraint.

The fix is simple: **drop the existing tables first** (in the correct order
so that foreign-key dependencies are honoured) and then create the fresh
schema.
"""

# ---------------------------------------------------------------------------
# Helper functions for deterministic noise generation
# ---------------------------------------------------------------------------
RNG = random.Random(42)  # deterministic seed for reproducibility

ACQUIRERS = [
    "Hologic, Inc.",
    "MedTech Holdings",
    "Quantum BioHealth",
    "Apex Diagnostics",
]

TARGETS = [
    "Genova Imaging, LLC",
    "Photon Labs",
    "NeuroVita Corp.",
    "CardioPulse Ltd.",
    "Visionary Diagnostics",
    "NextGen Oncology",
]


def _random_date(start_year: int = 2006, end_year: int = 2010) -> str:
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    delta = end - start
    return (start + timedelta(days=RNG.randrange(delta.days))).date().isoformat()


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def drop_existing_tables(cur: sqlite3.Cursor) -> None:
    """Remove old tables to avoid NOT-NULL conflicts with legacy schemas."""
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;   -- allow unconditional drops

        DROP TABLE IF EXISTS equity_issuances;
        DROP TABLE IF EXISTS consideration_components;
        DROP TABLE IF EXISTS acquisitions;

        PRAGMA foreign_keys = ON;
        """
    )


def create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE acquisitions (
            id               INTEGER PRIMARY KEY,
            acquirer         TEXT NOT NULL,
            target           TEXT NOT NULL,
            acquisition_date TEXT NOT NULL               -- ISO-8601 (YYYY-MM-DD)
        );

        CREATE TABLE consideration_components (
            id               INTEGER PRIMARY KEY,
            acquisition_id   INTEGER NOT NULL,
            component_type   TEXT NOT NULL,              -- e.g. cash / equity / debt
            amount           REAL NOT NULL,              -- in thousands of USD
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );

        CREATE TABLE equity_issuances (
            id               INTEGER PRIMARY KEY,
            acquisition_id   INTEGER NOT NULL,
            share_class      TEXT NOT NULL,              -- “Common”, “Preferred”, …
            shares_issued    INTEGER NOT NULL,
            total_value      REAL NOT NULL,              -- in thousands of USD
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def insert_biolucent(cur: sqlite3.Cursor) -> None:
    """Insert the ground-truth Biolucent acquisition."""
    # acquisitions table
    cur.execute(
        """INSERT INTO acquisitions (acquirer, target, acquisition_date)
               VALUES (?, ?, ?)""",
        ("Hologic, Inc.", "Biolucent, Inc.", "2007-09-18"),
    )
    acquisition_id = cur.lastrowid

    # consideration components – the important equity component plus others
    components = [
        ("cash", 6800.0),
        ("equity", 63200.0),
        ("debt_assumed", 1600.0),
        ("transaction_fees", 1600.0),
    ]
    cur.executemany(
        """INSERT INTO consideration_components (acquisition_id, component_type, amount)
               VALUES (?, ?, ?)""",
        [(acquisition_id, ctype, amt) for ctype, amt in components],
    )

    # equity issuance – this row contains the critical numbers (2314, 63200)
    cur.execute(
        """INSERT INTO equity_issuances (acquisition_id, share_class, shares_issued, total_value)
               VALUES (?, ?, ?, ?)""",
        (acquisition_id, "Common", 2314, 63200.0),
    )


def insert_noise_acquisitions(cur: sqlite3.Cursor, n: int = 12) -> None:
    """Insert *n* random acquisitions to introduce distractors."""
    component_types = ["cash", "equity", "debt_assumed", "transaction_fees"]

    for _ in range(n):
        acquirer = RNG.choice(ACQUIRERS)
        target = RNG.choice(TARGETS) + f" #{RNG.randint(1, 99)}"
        date = _random_date()

        cur.execute(
            """INSERT INTO acquisitions (acquirer, target, acquisition_date) VALUES (?,?,?)""",
            (acquirer, target, date),
        )
        aid = cur.lastrowid

        RNG.shuffle(component_types)
        num_components = RNG.randint(1, 4)
        for ctype in component_types[:num_components]:
            amount = round(RNG.uniform(1000, 200000), 1)
            cur.execute(
                """INSERT INTO consideration_components (acquisition_id, component_type, amount)
                       VALUES (?,?,?)""",
                (aid, ctype, amount),
            )
            if ctype == "equity":
                # only create equity_issuances when the component is equity
                shares = RNG.randint(1000, 100000)
                cur.execute(
                    """INSERT INTO equity_issuances (acquisition_id, share_class, shares_issued, total_value)
                           VALUES (?,?,?,?)""",
                    (aid, "Common", shares, amount),
                )


# ---------------------------------------------------------------------------
# Build / CLI
# ---------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    drop_existing_tables(cur)
    create_schema(cur)
    insert_biolucent(cur)
    insert_noise_acquisitions(cur, n=12)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB (fixed version)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite database file path.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")