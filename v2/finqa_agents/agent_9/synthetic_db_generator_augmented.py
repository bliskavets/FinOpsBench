import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a **richer, more relational** SQLite database for the
share-repurchase scenario.  The schema is intentionally more complicated than
in the minimal version so that agentic models must reason through multiple
joins / tool invocations to obtain the final answer.

Schema (foreign-key relationships in parenteses):

  1. share_authorisations
        id                INTEGER  PRIMARY KEY
        authorisation_dt  TEXT     ISO-date (yyyy-mm-dd)
        amount_millions   REAL     Authorised dollar value
        description       TEXT

  2. repurchase_periods
        id                INTEGER  PRIMARY KEY
        label             TEXT     Human readable period label
        start_dt          TEXT     ISO-date
        end_dt            TEXT     ISO-date
        authorisation_id  INTEGER  FK → share_authorisations(id)

  3. repurchase_transactions
        id                INTEGER  PRIMARY KEY
        period_id         INTEGER  FK → repurchase_periods(id)
        txn_type          TEXT     ENUM('public', 'tax_withhold')
        shares            INTEGER  Number of shares in the transaction
        price_per_share   REAL     USD paid per share

Only the **December 2018** period (period_id = 4) is ultimately relevant to the
question, but additional periods / transactions are inserted to mislead naïve
agents.
"""

def make_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS repurchase_transactions;
        DROP TABLE IF EXISTS repurchase_periods;
        DROP TABLE IF EXISTS share_authorisations;

        CREATE TABLE share_authorisations (
            id               INTEGER PRIMARY KEY,
            authorisation_dt TEXT NOT NULL,
            amount_millions  REAL NOT NULL,
            description      TEXT
        );

        CREATE TABLE repurchase_periods (
            id               INTEGER PRIMARY KEY,
            label            TEXT NOT NULL,
            start_dt         TEXT NOT NULL,
            end_dt           TEXT NOT NULL,
            authorisation_id INTEGER,
            FOREIGN KEY(authorisation_id) REFERENCES share_authorisations(id)
        );

        CREATE TABLE repurchase_transactions (
            id              INTEGER PRIMARY KEY,
            period_id       INTEGER NOT NULL,
            txn_type        TEXT NOT NULL,                 -- 'public' | 'tax_withhold'
            shares          INTEGER NOT NULL,
            price_per_share REAL    NOT NULL,
            FOREIGN KEY(period_id) REFERENCES repurchase_periods(id)
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Share-authorisation records
    # ------------------------------------------------------------------
    authorisations = [
        (1, "2017-01-15", 525.0, "January 2017 authorisation ($525 m)"),
        (2, "2019-02-01", 500.0, "February 2019 authorisation ($500 m)"),
    ]
    cur.executemany(
        "INSERT INTO share_authorisations(id, authorisation_dt, amount_millions, description)"
        " VALUES (?,?,?,?);",
        authorisations,
    )

    # ------------------------------------------------------------------
    # 2) Repurchase periods (a mix of relevant and irrelevant ones)
    # ------------------------------------------------------------------
    periods = [
        (
            1,
            "Q4 2017 – October 1 2017 → December 30 2017",
            "2017-10-01",
            "2017-12-30",
            1,
        ),
        (
            2,
            "September 30 2018 → November 3 2018",
            "2018-09-30",
            "2018-11-03",
            1,
        ),
        (
            3,
            "November 4 2018 → December 1 2018",
            "2018-11-04",
            "2018-12-01",
            1,
        ),
        (
            4,
            "December 2 2018 → December 29 2018",
            "2018-12-02",
            "2018-12-29",
            1,
        ),
        (
            5,
            "Q1 2019 – January 1 2019 → March 30 2019",
            "2019-01-01",
            "2019-03-30",
            2,
        ),
    ]
    cur.executemany(
        "INSERT INTO repurchase_periods(id, label, start_dt, end_dt, authorisation_id)"
        " VALUES (?,?,?,?,?);",
        periods,
    )

    # ------------------------------------------------------------------
    # 3) Detailed repurchase transactions (public programme vs tax-withhold)
    # ------------------------------------------------------------------
    txns = [
        # ---- Period 2 (Sep 30 – Nov 3 2018) ----
        (201, 2, "public",       495_543, 42.64),
        (202, 2, "tax_withhold",  48_357, 42.64),

        # ---- Period 3 (Nov 4 – Dec 1 2018) ----
        (301, 3, "public",       623_692, 44.49),
        (302, 3, "tax_withhold",  26_356, 44.49),

        # ---- Period 4 (Dec 2 – Dec 29 2018) ----  ← relevant to the question
        (401, 4, "public",       1_203_690, 42.61),
        (402, 4, "tax_withhold",   123_967, 42.61),

        # ---- Period 5 (Q1 2019) – distraction ----
        (501, 5, "public",         780_000, 45.10),
        (502, 5, "tax_withhold",    20_000, 45.10),
    ]
    cur.executemany(
        "INSERT INTO repurchase_transactions(id, period_id, txn_type, shares, price_per_share)"
        " VALUES (?,?,?,?,?);",
        txns,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for the share-repurchase scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path of the SQLite database file.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = make_connection(db_path)
    try:
        create_schema(conn)
        insert_seed_data(conn)
        print(f"Augmented synthetic database created at '{db_path.resolve()}'")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
