import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* version of the database generator makes the data model
significantly richer than in the minimal environment.  The objective is to
increase the number of hops an agent must traverse and to introduce extra –
potentially distracting – information while still preserving a path that leads
unambiguously to the correct answer ("68%\n").

Key design decisions
====================
1.  Stand-by and commercial letters-of-credit are now modelled separately via a
    dimensional table `loc_categories`.
2.  Secured-percentage figures are stored in `loc_security`, which references
    `loc_categories` **and** includes additional years that are *not* required
    for the final answer (to act as decoys).
3.  Irrelevant but realistic finance data (commitment amounts, swap rates, …)
    is housed in extra tables.  Agents that wander off the optimal path will
    waste tool calls exploring these.

Schema overview
---------------
• loc_categories(id PK, name TEXT UNIQUE)
• loc_security(id PK, category_id FK, fiscal_year INT, secured_percentage INT)
• commitment_types(id PK, name TEXT UNIQUE)
• commitments(id PK, commitment_type_id FK, fiscal_year INT, amount_mn REAL)

Only the first two tables are *needed* to compute the answer; the remainder are
noise.
"""

###############################################################################
# Schema helpers                                                               #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Dimension tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loc_categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitment_types (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact tables ------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loc_security (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id        INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            secured_percentage INTEGER NOT NULL,
            UNIQUE(category_id, fiscal_year),
            FOREIGN KEY(category_id) REFERENCES loc_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitments (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type_id INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            amount_mn          REAL    NOT NULL,
            FOREIGN KEY(commitment_type_id) REFERENCES commitment_types(id)
        );
        """
    )

    conn.commit()

###############################################################################
# Seeding helpers                                                              #
###############################################################################

def seed_loc_categories(cur: sqlite3.Cursor) -> dict[str, int]:
    """Insert LOC categories and return mapping name → id."""
    categories = [
        "standby",
        "commercial",
        "revolving",   # irrelevant distractor
    ]
    cur.executemany("INSERT OR IGNORE INTO loc_categories(name) VALUES (?);", [(n,) for n in categories])
    cur.execute("SELECT id, name FROM loc_categories;")
    return {name: cid for cid, name in cur.fetchall()}


def seed_commitment_types(cur: sqlite3.Cursor) -> dict[str, int]:
    types = [
        "commitments to extend credit",
        "letters of credit",
        "forward mortgage contracts",
        "non-cancelable leases",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO commitment_types(name) VALUES (?);", [(n,) for n in types]
    )
    cur.execute("SELECT id, name FROM commitment_types;")
    return {name: cid for cid, name in cur.fetchall()}


def seed_loc_security(cur: sqlite3.Cursor, cat_ids: dict[str, int]):
    """Populate loc_security with BOTH relevant and irrelevant rows."""
    records = [
        # ------------- Relevant rows (standby) -----------------------------
        (cat_ids["standby"], 2008, 66),
        (cat_ids["standby"], 2007, 70),
        # Extra years (decoys)
        (cat_ids["standby"], 2009, 68),
        (cat_ids["standby"], 2006, 72),

        # ------------- Irrelevant category (commercial LOC) ---------------
        (cat_ids["commercial"], 2008, 45),
        (cat_ids["commercial"], 2007, 48),
        (cat_ids["commercial"], 2009, 50),

        # ------------- Completely irrelevant category ---------------------
        (cat_ids["revolving"], 2008, 60),
        (cat_ids["revolving"], 2007, 61),
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO loc_security(category_id, fiscal_year, secured_percentage)
        VALUES (?,?,?);
        """,
        records,
    )


def seed_commitments(cur: sqlite3.Cursor, type_ids: dict[str, int]):
    # Data taken from the table in the narrative (for realism, not needed).
    commit_records = [
        # commitment_type_id, fiscal_year, amount_mn
        (type_ids["commitments to extend credit"], 2008, 49470),
        (type_ids["commitments to extend credit"], 2007, 49788),
        (type_ids["letters of credit"], 2008, 8951),
        (type_ids["letters of credit"], 2007, 8522),
        # Forward contracts to sell mortgage loans
        (type_ids["forward mortgage contracts"], 2008, 3235),
        (type_ids["forward mortgage contracts"], 2007, 1511),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO commitments(commitment_type_id, fiscal_year, amount_mn) VALUES (?,?,?);",
        commit_records,
    )

###############################################################################
# Main                                                                         #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        cur = conn.cursor()

        # ----------- Populate dimension tables and retrieve IDs ------------
        cat_ids = seed_loc_categories(cur)
        type_ids = seed_commitment_types(cur)

        # ----------- Populate fact tables ----------------------------------
        seed_loc_security(cur, cat_ids)
        seed_commitments(cur, type_ids)

        conn.commit()
        print(f"Augmented synthetic DB generated at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
