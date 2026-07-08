import argparse
import os
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator.
We model a tiny equity-compensation domain with multiple tables, foreign-keys and
extraneous data so that retrieving the RSU fair values for 2016 and 2017
requires several reasoning hops (company → award type → grants → aggregation).
The final averages for RSU grants are identical to those contained in the
original, simpler database so that the correct numerical answer (1.4 %) is
preserved.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Synthetic reference data
# ---------------------------------------------------------------------------
COMPANIES = [
    (1, "ACME Corp"),  # the company described in the scenario
    (2, "Global Fakes Inc"),  # noise company – not relevant for the answer
]

AWARD_TYPES = [
    (1, "RSU"),
    (2, "SVA"),
    (3, "PhantomStock"),  # extra award type to mislead an agent
]

# Grant tuples: (grant_id, company_id, award_type_id, year, fair_value, cancelled)
#   cancelled = 0 → active grant, cancelled = 1 → forfeited grant (ignored in calc)
GRANTS = [
    # RSU grants (ACME) – three grants per year, average equals scenario value
    (101, 1, 1, 2016, 71.40, 0),
    (102, 1, 1, 2016, 71.46, 0),
    (103, 1, 1, 2016, 71.52, 0),

    (201, 1, 1, 2017, 72.40, 0),
    (202, 1, 1, 2017, 72.47, 0),
    (203, 1, 1, 2017, 72.54, 0),

    (301, 1, 1, 2018, 70.80, 0),
    (302, 1, 1, 2018, 70.95, 0),
    (303, 1, 1, 2018, 71.10, 0),

    # SVA grants (ACME) – irrelevant to the question
    (401, 1, 2, 2016, 48.60, 0),
    (402, 1, 2, 2017, 66.20, 0),
    (403, 1, 2, 2018, 48.50, 0),

    # Grants for a different company to add noise
    (501, 2, 1, 2016, 55.00, 0),
    (502, 2, 1, 2017, 56.00, 0),
    (503, 2, 1, 2017, 57.00, 1),  # cancelled – should be ignored by logic/tools
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _connect(db_file: str) -> sqlite3.Connection:
    """Create a SQLite DB connection ensuring the parent directory exists."""
    Path(db_file).expanduser().parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_file)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing objects so the generator is idempotent.
    cur.execute("DROP TABLE IF EXISTS grants;")
    cur.execute("DROP TABLE IF EXISTS award_types;")
    cur.execute("DROP TABLE IF EXISTS companies;")

    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE award_types (
            award_type_id INTEGER PRIMARY KEY,
            name          TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE grants (
            grant_id       INTEGER PRIMARY KEY,
            company_id     INTEGER NOT NULL,
            award_type_id  INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            fair_value     REAL    NOT NULL,
            cancelled      INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (company_id)    REFERENCES companies(company_id),
            FOREIGN KEY (award_type_id) REFERENCES award_types(award_type_id)
        );
        """
    )

    conn.commit()


def _populate(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?);", COMPANIES)
    cur.executemany("INSERT INTO award_types (award_type_id, name) VALUES (?, ?);", AWARD_TYPES)
    cur.executemany(
        """
        INSERT INTO grants (grant_id, company_id, award_type_id, year, fair_value, cancelled)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        GRANTS,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main(output: str = DB_DEFAULT_PATH):
    if os.path.exists(output):
        os.remove(output)

    conn = _connect(output)
    try:
        _create_schema(conn)
        _populate(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path to SQLite DB (default: synthetic_finance.db)")
    args = parser.parse_args()
    main(args.output)
