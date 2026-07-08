import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py  – **FIXED VERSION**

Root-cause of the previous crash
--------------------------------
The first (non-augmented) generator already created a file named
`synthetic_finance.db` whose table `acquisitions` lacked the column
`closed_year`.  Because we used a *CREATE TABLE IF NOT EXISTS* clause, the
old (incompatible) table remained untouched and the subsequent `INSERT`
that referred to the new column failed.

Fix
---
We now *force-recreate* the whole schema so that the augmented generator is
idempotent even if a prior run produced an outdated schema.
This is achieved by **dropping** any pre-existing tables **before** issuing
`CREATE TABLE` statements.

The rest of the logic (richer schema, extra noise data) is unchanged.
"""

###############################################################################
#  Schema helpers                                                              #
###############################################################################

def drop_existing_tables(conn: sqlite3.Connection):
    """Drop tables that may already exist so we can recreate them with the
    up-to-date augmented design."""
    cur = conn.cursor()
    for table in [
        "fx_rates",
        "site_commitments",
        "price_components",
        "acquisitions",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {table}")
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    """Create the **augmented** schema from scratch."""
    # First make sure we start from a clean slate.
    drop_existing_tables(conn)

    cur = conn.cursor()

    # Core table – high-level acquisition metadata
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id           INTEGER PRIMARY KEY,
            name         TEXT    NOT NULL,
            closed_year  INTEGER NOT NULL
        );
        """
    )

    # Monetary information split into possibly multiple rows per acquisition
    cur.execute(
        """
        CREATE TABLE price_components (
            acquisition_id  INTEGER NOT NULL,
            component_type  TEXT    NOT NULL,
            amount_million  REAL    NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # Site / tower counts – different commitment kinds
    cur.execute(
        """
        CREATE TABLE site_commitments (
            acquisition_id  INTEGER NOT NULL,
            commitment_type TEXT    NOT NULL,
            site_count      INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # Irrelevant FX rates table (noise)
    cur.execute(
        """
        CREATE TABLE fx_rates (
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            year     INTEGER NOT NULL,
            PRIMARY KEY(currency, year)
        );
        """
    )

    conn.commit()

###############################################################################
#  Data seeding helpers                                                        #
###############################################################################

def _insert_acquisition(cur: sqlite3.Cursor, name: str, closed_year: int) -> int:
    cur.execute(
        "INSERT INTO acquisitions (name, closed_year) VALUES (?, ?)",
        (name, closed_year),
    )
    return cur.lastrowid


def _add_price_components(
    cur: sqlite3.Cursor,
    acquisition_id: int,
    components: List[Tuple[str, float]],
):
    cur.executemany(
        """
        INSERT INTO price_components (acquisition_id, component_type, amount_million)
        VALUES (?, ?, ?)
        """,
        [(acquisition_id, comp_type, amount) for comp_type, amount in components],
    )


def _add_site_commitments(
    cur: sqlite3.Cursor,
    acquisition_id: int,
    commitments: List[Tuple[str, int]],
):
    cur.executemany(
        """
        INSERT INTO site_commitments (acquisition_id, commitment_type, site_count)
        VALUES (?, ?, ?)
        """,
        [(acquisition_id, ctype, count) for ctype, count in commitments],
    )


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------- 1) Target acquisition: Colombia Movil -------------
    col_id = _insert_acquisition(cur, "Colombia Movil Acquisition", 2012)

    # Break the total 182.0 M into two components to force the agent to SUM them
    _add_price_components(
        cur,
        col_id,
        [
            ("base_price", 164.7),
            ("contingent_consideration", 17.3),  # 164.7 + 17.3 = 182.0
            # Noise component that should not be counted (fees were paid separately)
            ("transaction_fees", 4.0),
        ],
    )

    # Site commitments: maximum (what we want) and completed (noise)
    _add_site_commitments(
        cur,
        col_id,
        [
            ("maximum", 2126),
            ("completed", 1526),
        ],
    )

    # ------------- 2) Decoy acquisition with tricky numbers -------------
    alpha_id = _insert_acquisition(cur, "AlphaTel Towers Purchase", 2013)
    _add_price_components(cur, alpha_id, [("aggregate", 75.5)])
    _add_site_commitments(cur, alpha_id, [("maximum", 820)])

    # ------------- 3) Another decoy acquisition -------------
    beta_id = _insert_acquisition(cur, "BetaComms Rural Expansion", 2014)
    _add_price_components(cur, beta_id, [("aggregate", 230.0)])
    _add_site_commitments(cur, beta_id, [("maximum", 3000)])

    # ------------- 4) Populate irrelevant FX rate noise -------------
    cur.executemany(
        "INSERT INTO fx_rates (currency, usd_rate, year) VALUES (?, ?, ?)",
        [
            ("EUR", 1.12, 2012),
            ("COP", 0.00053, 2012),
            ("EUR", 1.10, 2013),
        ],
    )

    conn.commit()

###############################################################################
#  Main CLI entry-point                                                        #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with a richer schema.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite file to create / overwrite (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure target directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
