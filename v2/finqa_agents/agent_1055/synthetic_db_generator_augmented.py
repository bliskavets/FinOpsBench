"""synthetic_db_generator_augmented.py
Builds a *richer* sqlite database for the Marathon-Oil lease-obligation
scenario.  The schema is intentionally more granular (and therefore harder to
navigate) than the minimal version produced in `synthetic_db_generator.py`.

Schema overview (entity-relationship):

    lease_category ─┐               footnote
                     ├── lease_obligation ─── obligation_footnote_map ─┐
    (1-n)            └──────────────────────────────────────────────────┘

Tables
------
1. lease_category
   • category_id  INTEGER PRIMARY KEY AUTOINCREMENT
   • name         TEXT UNIQUE           – e.g. "capital", "operating", …

2. lease_obligation
   • obligation_id INTEGER PRIMARY KEY AUTOINCREMENT
   • category_id   INTEGER  – FK⇒lease_category.category_id
   • year_bucket   TEXT     – label appearing in disclosure ("2009", …, "later years")
   • obligation_mil INTEGER – undiscounted minimum lease payment (USD millions)

3. footnote
   • footnote_id  INTEGER PRIMARY KEY AUTOINCREMENT
   • item         TEXT UNIQUE  – symbolic identifier (e.g. "assets_under_construction_2008")
   • description  TEXT         – human-readable text (irrelevant for the agent)
   • amount_mil   INTEGER      – value in millions

4. obligation_footnote_map (many-to-many bridge)
   • obligation_id  INTEGER  – FK⇒lease_obligation.obligation_id
   • footnote_id    INTEGER  – FK⇒footnote.footnote_id

The *only* economically relevant link for the current question is that every
capital-lease obligation row is linked to the footnote that states
"335 million relates to assets under construction".  All other link records and
many categories/obligations are decoys to add noise.

The script accepts an output path via `--output` (default: `synthetic_finance.db`).
Running it will **overwrite** any existing file at that path.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Static, deterministic data – easy to reason about for the reference plan yet
# noisy enough to trip up naïve agents.
###############################################################################

CAPITAL_LEASE_ROWS: List[Tuple[str, int]] = [
    ("2009", 40),
    ("2010", 45),
    ("2011", 47),
    ("2012", 60),
    ("2013", 39),
    ("later years", 426),
]

# Decoy operating-lease obligations – irrelevant to the asked question.
OPERATING_LEASE_ROWS: List[Tuple[str, int]] = [
    ("2009", 181),
    ("2010", 133),
    ("2011", 110),
    ("2012", 100),
    ("2013", 85),
    ("later years", 379),
]

# Another decoy lease category: short-term rentals (made-up numbers)
SHORT_TERM_LEASE_ROWS: List[Tuple[str, int]] = [
    ("2009", 12),
    ("2010", 11),
    ("2011", 10),
    ("2012", 9),
    ("2013", 8),
]

# Footnotes – only one matters; others are red-herrings.
FOOTNOTES: List[Tuple[str, str, int]] = [
    (
        "assets_under_construction_2008",
        "Portion of capital-lease total that relates to assets under construction as of 31-Dec-2008.",
        335,
    ),
    (
        "residual_value_guarantees",
        "Estimate of residual value guarantees tied to operating leases.",
        55,
    ),
    (
        "contingent_rentals",
        "Potential contingent rentals not included in minimum payments.",
        29,
    ),
]

###############################################################################
# Helpers
###############################################################################


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE lease_category (
            category_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_obligation (
            obligation_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id    INTEGER NOT NULL,
            year_bucket    TEXT NOT NULL,
            obligation_mil INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES lease_category(category_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE footnote (
            footnote_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item        TEXT UNIQUE NOT NULL,
            description TEXT,
            amount_mil  INTEGER NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE obligation_footnote_map (
            obligation_id INTEGER NOT NULL,
            footnote_id   INTEGER NOT NULL,
            FOREIGN KEY (obligation_id) REFERENCES lease_obligation(obligation_id),
            FOREIGN KEY (footnote_id)   REFERENCES footnote(footnote_id),
            PRIMARY KEY (obligation_id, footnote_id)
        )
        """
    )

    conn.commit()


def populate_static_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert categories
    category_names = ["capital", "operating", "short-term", "finance"]
    cur.executemany(
        "INSERT INTO lease_category (name) VALUES (?)",
        [(n,) for n in category_names],
    )
    # Map name → id for convenience
    cur.execute("SELECT category_id, name FROM lease_category")
    cat_id_by_name = {name: cid for cid, name in cur.fetchall()}

    # Helper to insert rows
    def insert_obligations(rows: List[Tuple[str, int]], cat_name: str):
        cat_id = cat_id_by_name[cat_name]
        cur.executemany(
            "INSERT INTO lease_obligation (category_id, year_bucket, obligation_mil) VALUES (?, ?, ?)",
            [(cat_id, year, amt) for year, amt in rows],
        )

    insert_obligations(CAPITAL_LEASE_ROWS, "capital")
    insert_obligations(OPERATING_LEASE_ROWS, "operating")
    insert_obligations(SHORT_TERM_LEASE_ROWS, "short-term")

    # Insert footnotes
    cur.executemany(
        "INSERT INTO footnote (item, description, amount_mil) VALUES (?, ?, ?)",
        FOOTNOTES,
    )

    # Link every capital-lease obligation to the assets-under-construction footnote.
    # (This is overkill in real life but ensures there is an *explicit* join
    # path an agent could discover.)
    cur.execute(
        "SELECT footnote_id FROM footnote WHERE item = ?",
        ("assets_under_construction_2008",),
    )
    (auc_footnote_id,) = cur.fetchone()

    cur.execute(
        """
        SELECT obligation_id FROM lease_obligation lo
        JOIN lease_category lc ON lc.category_id = lo.category_id
        WHERE lc.name = 'capital'
        """
    )
    capital_obligation_ids = [row[0] for row in cur.fetchall()]

    cur.executemany(
        "INSERT INTO obligation_footnote_map (obligation_id, footnote_id) VALUES (?, ?)",
        [(oid, auc_footnote_id) for oid in capital_obligation_ids],
    )

    conn.commit()

###############################################################################
# Entry-point
###############################################################################


def build_db(db_path: Path) -> None:
    """Create (or overwrite) the sqlite DB at *db_path* with the augmented schema."""
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_static_data(conn)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
