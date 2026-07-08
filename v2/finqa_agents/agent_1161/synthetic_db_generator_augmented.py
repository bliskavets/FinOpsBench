#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

Augmented version of the database generator.  Compared with the minimal
schema, this edition introduces an additional logical separation between
*period definition* (table ``periods``) and the *repurchase statistics*
(table ``repurchase_stats``).  We also sprinkle unrelated / decoy
periods into the data set to enlarge the search space for the agent.

The *correct* information required to answer our target question is
still present, yet an agent now needs more steps (joins or multiple tool
calls) to isolate the pertinent rows.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Dict

###############################################################################
# Helper functions
###############################################################################

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create (and overwrite if exists) the SQLite database file."""
    if db_path.exists():
        db_path.unlink()  # start fresh every time
    conn = sqlite3.connect(db_path)
    return conn


def initialise_schema(conn: sqlite3.Connection) -> None:
    """Create all tables needed for the augmented environment."""
    cur = conn.cursor()

    # ----------------------------------------------------------------------------
    # Core business tables
    # ----------------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS periods (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            label        TEXT  NOT NULL,
            start_date   TEXT  NOT NULL,  -- ISO‐8601 YYYY-MM-DD
            end_date     TEXT  NOT NULL   -- ISO‐8601 YYYY-MM-DD
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_stats (
            period_id        INTEGER PRIMARY KEY,              -- 1-to-1 with periods.id
            shares_purchased INTEGER NOT NULL,
            average_price    REAL    NOT NULL,                 -- USD per share

            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )

    # ----------------------------------------------------------------------------
    # Red-herring table – tracks board authorisations, totally irrelevant for the
    # final answer but adds extra noise to the schema.
    # ----------------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_authorisations (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            board_date         TEXT  NOT NULL,
            authorised_amount  REAL  NOT NULL  -- in millions USD
        );
        """
    )

    conn.commit()


def populate_periods(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert several fiscal periods and return a mapping from *label* to *id*.

    We add both the *true* periods that comprise the last three months of
    2018 **and** additional decoy periods spanning other dates.
    """
    period_rows: List[Dict] = [
        # -------------------  RELEVANT PERIODS  -------------------
        {
            "label": "Sep 30 2018 – Nov 3 2018",
            "start_date": "2018-09-30",
            "end_date": "2018-11-03",
        },
        {
            "label": "Nov 4 2018 – Dec 1 2018",
            "start_date": "2018-11-04",
            "end_date": "2018-12-01",
        },
        {
            "label": "Dec 2 2018 – Dec 29 2018",
            "start_date": "2018-12-02",
            "end_date": "2018-12-29",
        },
        # -------------------  DECOY PERIODS  ----------------------
        {
            "label": "Jan 1 2018 – Mar 31 2018",
            "start_date": "2018-01-01",
            "end_date": "2018-03-31",
        },
        {
            "label": "Apr 1 2018 – Jun 30 2018",
            "start_date": "2018-04-01",
            "end_date": "2018-06-30",
        },
        {
            "label": "Jul 1 2018 – Sep 29 2018",
            "start_date": "2018-07-01",
            "end_date": "2018-09-29",
        },
        {
            "label": "Dec 30 2018 – Feb 2 2019",
            "start_date": "2018-12-30",
            "end_date": "2019-02-02",
        },
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO periods (label, start_date, end_date)
        VALUES (:label, :start_date, :end_date);
        """,
        period_rows,
    )

    conn.commit()

    # Build mapping label -> id
    cur.execute("SELECT id, label FROM periods")
    mapping = {row[1]: row[0] for row in cur.fetchall()}
    return mapping


def populate_repurchase_stats(conn: sqlite3.Connection, period_id_map: Dict[str, int]) -> None:
    """Insert share‐repurchase statistics for **all** periods."""

    stats_rows: List[Dict] = [
        # Relevant periods – figures taken from the disclosure text
        {
            "period_label": "Sep 30 2018 – Nov 3 2018",
            "shares": 543_900,
            "price": 42.64,
        },
        {
            "period_label": "Nov 4 2018 – Dec 1 2018",
            "shares": 650_048,
            "price": 44.49,
        },
        {
            "period_label": "Dec 2 2018 – Dec 29 2018",
            "shares": 1_327_657,
            "price": 42.61,
        },
        # Decoy periods – arbitrary fake numbers
        {
            "period_label": "Jan 1 2018 – Mar 31 2018",
            "shares": 100_000,
            "price": 38.12,
        },
        {
            "period_label": "Apr 1 2018 – Jun 30 2018",
            "shares": 150_000,
            "price": 40.05,
        },
        {
            "period_label": "Jul 1 2018 – Sep 29 2018",
            "shares": 200_000,
            "price": 41.00,
        },
        {
            "period_label": "Dec 30 2018 – Feb 2 2019",
            "shares": 75_000,
            "price": 43.25,
        },
    ]

    # Transform into rows compatible with the DB schema
    repurchase_rows = [
        {
            "period_id": period_id_map[item["period_label"]],
            "shares_purchased": item["shares"],
            "average_price": item["price"],
        }
        for item in stats_rows
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO repurchase_stats (period_id, shares_purchased, average_price)
        VALUES (:period_id, :shares_purchased, :average_price);
        """,
        repurchase_rows,
    )

    conn.commit()


def populate_authorisations(conn: sqlite3.Connection) -> None:
    """Insert a couple of board authorisation records (noise)."""
    authorisations = [
        {"board_date": "2017-01-15", "authorised_amount": 525.0},
        {"board_date": "2019-02-20", "authorised_amount": 500.0},
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO share_authorisations (board_date, authorised_amount)
        VALUES (:board_date, :authorised_amount);
        """,
        authorisations,
    )
    conn.commit()

###############################################################################
# Main entry point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()

    with create_connection(db_path) as conn:
        initialise_schema(conn)
        period_id_map = populate_periods(conn)  # returns mapping label -> id
        populate_repurchase_stats(conn, period_id_map)
        populate_authorisations(conn)

    print(f"[augmented-db] SQLite database created at: {db_path}")


if __name__ == "__main__":
    main()
