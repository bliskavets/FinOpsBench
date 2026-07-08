"""synthetic_db_generator_augmented.py

Augmented version of the synthetic finance database generator.  The goal of
this version is to provide a richer, more realistic schema with distracting
information so that retrieving the final answer becomes a multi-hop task.  The
key data points required to answer the evaluation question are still present
but now live in different tables and are surrounded by additional, irrelevant
rows.

Schema overview
===============
 1. properties
       id                 INTEGER  PK
       name               TEXT
       city               TEXT
       address            TEXT

 2. valuations
       id                 INTEGER  PK
       property_id        INTEGER  -> properties(id)
       valuation_type     TEXT      e.g. "consolidated_interest", "tax_assessed"
       amount_million     REAL      monetary value in millions USD
       valuation_date     TEXT      ISO date string

 3. acquisitions
       id                 INTEGER  PK
       property_id        INTEGER  -> properties(id)
       interest_percent   REAL      percent of economic interest acquired
       transaction_date   TEXT      ISO date string
       description        TEXT

 4. mortgages   – purely distractor table for this task
       id                 INTEGER  PK
       property_id        INTEGER
       outstanding_amount_million REAL
       interest_rate      REAL      (annual %)
       maturity_date      TEXT

Only the entries in `valuations` with valuation_type = "consolidated_interest"
and the matching row in `acquisitions` are needed to compute the answer for the
property "521 Fifth Avenue".  Everything else is noise.
"""

from __future__ import annotations

import argparse
import sqlite3
import os
from datetime import date

###############################################################################
# Helper functions
###############################################################################

_DB_DEFAULT_PATH = "synthetic_finance.db"


def _reset_schema(conn: sqlite3.Connection) -> None:
    """Drop old tables (if any) and recreate the augmented schema."""
    cur = conn.cursor()

    # Drop existing tables if they exist so that reruns are deterministic.
    cur.executescript(
        """
        DROP TABLE IF EXISTS mortgages;
        DROP TABLE IF EXISTS acquisitions;
        DROP TABLE IF EXISTS valuations;
        DROP TABLE IF EXISTS properties;
        """
    )

    # ------------------------------------------------------------------
    # properties
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE properties (
            id       INTEGER PRIMARY KEY,
            name     TEXT NOT NULL,
            city     TEXT,
            address  TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # valuations
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE valuations (
            id               INTEGER PRIMARY KEY,
            property_id      INTEGER NOT NULL,
            valuation_type   TEXT NOT NULL,
            amount_million   REAL NOT NULL,
            valuation_date   TEXT,
            FOREIGN KEY(property_id) REFERENCES properties(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # acquisitions
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id               INTEGER PRIMARY KEY,
            property_id      INTEGER NOT NULL,
            interest_percent REAL NOT NULL,
            transaction_date TEXT,
            description      TEXT,
            FOREIGN KEY(property_id) REFERENCES properties(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # mortgages  (distractor table)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE mortgages (
            id                         INTEGER PRIMARY KEY,
            property_id                INTEGER NOT NULL,
            outstanding_amount_million REAL,
            interest_rate              REAL,
            maturity_date              TEXT,
            FOREIGN KEY(property_id) REFERENCES properties(id)
        );
        """
    )

    conn.commit()


def _insert_core_data(conn: sqlite3.Connection) -> None:
    """Populate the tables with both relevant and irrelevant rows."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Step 1: insert properties and keep a mapping name -> id
    # ------------------------------------------------------------------
    properties = [
        ("521 Fifth Avenue", "New York", "521 Fifth Avenue, NY 10175"),
        ("1515 Broadway", "New York", "1515 Broadway, NY 10036"),
        ("125 Park Avenue", "New York", "125 Park Avenue, NY 10017"),
        ("100 Church Street", "New York", "100 Church Street, NY 10007"),
        # A couple of distractor properties
        ("1 Infinite Loop", "Cupertino", "1 Infinite Loop, CA 95014"),
        ("1600 Amphitheatre Parkway", "Mountain View", "1600 Amphitheatre Pkwy, CA 94043"),
    ]

    name_to_id: dict[str, int] = {}
    for name, city, address in properties:
        cur.execute(
            "INSERT INTO properties (name, city, address) VALUES (?, ?, ?);",
            (name, city, address),
        )
        name_to_id[name] = cur.lastrowid

    # ------------------------------------------------------------------
    # Step 2: valuations  – multiple valuation types & dates per property
    # ------------------------------------------------------------------
    valuations_rows = [
        # Relevant valuation for 521 Fifth Avenue
        (
            name_to_id["521 Fifth Avenue"],
            "consolidated_interest",  # <-- The one we need
            245.7,
            "2011-01-20",
        ),
        # Other (distractor) valuations for the same property
        (name_to_id["521 Fifth Avenue"], "tax_assessed", 220.0, "2010-12-31"),
        (name_to_id["521 Fifth Avenue"], "purchase_price_allocation", 257.143, "2011-01-20"),
        (name_to_id["521 Fifth Avenue"], "market_value_estimate", 260.0, str(date.today())),

        # Valuations for 1515 Broadway
        (name_to_id["1515 Broadway"], "consolidated_interest", 1_230.0, "2011-04-05"),
        (name_to_id["1515 Broadway"], "tax_assessed", 1_100.0, "2010-12-31"),

        # Valuations for 125 Park Avenue
        (name_to_id["125 Park Avenue"], "consolidated_interest", 330.0, "2010-08-10"),

        # Valuations for 100 Church Street
        (name_to_id["100 Church Street"], "consolidated_interest", 55.9, "2010-01-15"),

        # Completely irrelevant property valuations
        (name_to_id["1 Infinite Loop"], "consolidated_interest", 500.0, "2022-01-01"),
        (name_to_id["1600 Amphitheatre Parkway"], "consolidated_interest", 750.0, "2022-01-01"),
    ]

    cur.executemany(
        """
        INSERT INTO valuations (property_id, valuation_type, amount_million, valuation_date)
        VALUES (?, ?, ?, ?);
        """,
        valuations_rows,
    )

    # ------------------------------------------------------------------
    # Step 3: acquisitions  – note there can be multiple deals per property
    # ------------------------------------------------------------------
    acquisitions_rows = [
        # The acquisition we actually care about (49.9%)
        (
            name_to_id["521 Fifth Avenue"],
            49.9,
            "2011-01-25",
            "Acquired remaining interest from City Investment Fund to bring ownership to 100%",
        ),
        # An old, irrelevant acquisition for the same property
        (
            name_to_id["521 Fifth Avenue"],
            10.0,
            "2005-06-15",
            "Initial minority stake (irrelevant for current question)",
        ),
        # Acquisitions for other buildings
        (
            name_to_id["1515 Broadway"],
            31.5,
            "2011-04-01",
            "Purchase of minority stake from SITQ Immobilier",
        ),
        (
            name_to_id["125 Park Avenue"],
            100.0,
            "2010-08-10",
            "Outright purchase of the entire building",
        ),
    ]

    cur.executemany(
        """
        INSERT INTO acquisitions (property_id, interest_percent, transaction_date, description)
        VALUES (?, ?, ?, ?);
        """,
        acquisitions_rows,
    )

    # ------------------------------------------------------------------
    # Step 4: mortgages  – purely distractor information
    # ------------------------------------------------------------------
    mortgages_rows = [
        (name_to_id["521 Fifth Avenue"], 140.0, 2.0, "2013-04-15"),
        (name_to_id["1515 Broadway"], 458.8, 3.5, "2015-05-01"),
        (name_to_id["125 Park Avenue"], 146.25, 5.748, "2014-10-01"),
        (name_to_id["100 Church Street"], 0.0, 0.0, "2011-03-01"),
    ]
    cur.executemany(
        """
        INSERT INTO mortgages (property_id, outstanding_amount_million, interest_rate, maturity_date)
        VALUES (?, ?, ?, ?);
        """,
        mortgages_rows,
    )

    conn.commit()

###############################################################################
# Main entry-point
###############################################################################

def generate_augmented_db(db_path: str = _DB_DEFAULT_PATH) -> None:
    """Build the augmented synthetic finance database at *db_path*."""
    # Ensure parent directory exists (in case caller passes a sub-folder)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        _reset_schema(conn)
        _insert_core_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance database."
    )
    parser.add_argument(
        "--output",
        default=_DB_DEFAULT_PATH,
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
