import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""Synthetic DB Generator – Augmented Version
This script creates a richer / harder SQLite schema than the minimal one.
It introduces several tables and extra (irrelevant) rows so that solving the
main task requires navigating a slightly longer relational path while also
avoiding distractors.

Schema overview (only the part relevant for the Visa task is explained here):

reorganizations
    id              INTEGER  PK
    name            TEXT
    reorg_date      TEXT     ISO 8601 (YYYY-MM-DD)
    description     TEXT

purchase_consideration_summary
    id              INTEGER  PK
    reorg_id        INTEGER  FK → reorganizations(id)
    total_amount_mm REAL      Total purchase consideration (millions USD)

purchase_consideration_components
    id              INTEGER  PK
    summary_id      INTEGER  FK → purchase_consideration_summary(id)
    component_name  TEXT
    amount_mm       REAL      Component amount (millions USD)

financial_instruments
    id              INTEGER  PK
    component_id    INTEGER  FK → purchase_consideration_components(id)
    instrument_name TEXT      Human-readable instrument description
    instrument_type TEXT      e.g., 'equity', 'option', 'liability'

For the task, “Visa Inc. common stock” is inserted as an equity-type
financial instrument which belongs to a component that in turn belongs to the
purchase consideration summary for the Visa reorganization.

Several additional reorganizations (with their own data) are inserted as
noise so that agents cannot rely on naïve queries such as “SELECT * FROM …
LIMIT 1”.
"""


def create_database(db_path: str):
    # Ensure the parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist (idempotent)
    cur.executescript(
        """
        DROP TABLE IF EXISTS financial_instruments;
        DROP TABLE IF EXISTS purchase_consideration_components;
        DROP TABLE IF EXISTS purchase_consideration_summary;
        DROP TABLE IF EXISTS reorganizations;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE reorganizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            reorg_date TEXT NOT NULL,
            description TEXT
        );

        CREATE TABLE purchase_consideration_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reorg_id INTEGER NOT NULL,
            total_amount_mm REAL NOT NULL,
            FOREIGN KEY (reorg_id) REFERENCES reorganizations(id)
        );

        CREATE TABLE purchase_consideration_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            summary_id INTEGER NOT NULL,
            component_name TEXT NOT NULL,
            amount_mm REAL NOT NULL,
            FOREIGN KEY (summary_id) REFERENCES purchase_consideration_summary(id)
        );

        CREATE TABLE financial_instruments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            component_id INTEGER NOT NULL,
            instrument_name TEXT NOT NULL,
            instrument_type TEXT NOT NULL,
            FOREIGN KEY (component_id) REFERENCES purchase_consideration_components(id)
        );
        """
    )

    # --------------------------------------------
    # Data for Visa reorganization (our true task)
    # --------------------------------------------
    cur.execute(
        "INSERT INTO reorganizations (name, reorg_date, description) VALUES (?, ?, ?);",
        (
            "Visa Inc. 2007–2009 Reorganization",
            date(2007, 10, 1).isoformat(),
            "Series of transactions forming Visa Inc. and establishing the RRP."
        )
    )
    visa_reorg_id = cur.lastrowid

    # Insert the purchase consideration summary (total value)
    cur.execute(
        "INSERT INTO purchase_consideration_summary (reorg_id, total_amount_mm) VALUES (?, ?);",
        (visa_reorg_id, 18413.0)
    )
    visa_summary_id = cur.lastrowid

    # Components with their amounts
    components = [
        (visa_summary_id, "Visa Inc. common stock", 17935.0),
        (visa_summary_id, "Visa Europe put option", 346.0),
        (visa_summary_id, "Liability under framework agreement", 132.0)
    ]
    cur.executemany(
        "INSERT INTO purchase_consideration_components (summary_id, component_name, amount_mm) VALUES (?, ?, ?);",
        components
    )

    # Map component names to their freshly created IDs so we can reference them
    cur.execute(
        "SELECT id, component_name FROM purchase_consideration_components WHERE summary_id = ?;",
        (visa_summary_id,)
    )
    comp_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert financial instruments records (only one for the common stock, others remain without instrument for extra hops)
    cur.execute(
        "INSERT INTO financial_instruments (component_id, instrument_name, instrument_type) VALUES (?, ?, ?);",
        (comp_id_map["Visa Inc. common stock"], "Visa Inc. common stock", "equity")
    )

    # -------------------------------------------------------------
    # Noise / distractor data – another unrelated reorganization(s)
    # -------------------------------------------------------------
    other_reorgs = [
        (
            "ACME Corp. Merger 2015",
            date(2015, 6, 30).isoformat(),
            "Fictitious merger of ACME Corp. with RoadRunner Inc."
        ),
        (
            "Globex Acquisition 2012",
            date(2012, 2, 15).isoformat(),
            "Globex Corp. acquires umbrella division."
        )
    ]
    for name, reorg_date, desc in other_reorgs:
        cur.execute(
            "INSERT INTO reorganizations (name, reorg_date, description) VALUES (?, ?, ?);",
            (name, reorg_date, desc)
        )
        reorg_id = cur.lastrowid
        # Each has its own summary row and a few bogus components
        cur.execute(
            "INSERT INTO purchase_consideration_summary (reorg_id, total_amount_mm) VALUES (?, ?);",
            (reorg_id, 5000.0)
        )
        summary_id = cur.lastrowid
        bogus_components = [
            (summary_id, "Cash consideration", 3000.0),
            (summary_id, "Stock issuance", 1800.0),
            (summary_id, "Advisory fees", 200.0)
        ]
        cur.executemany(
            "INSERT INTO purchase_consideration_components (summary_id, component_name, amount_mm) VALUES (?, ?, ?);",
            bogus_components
        )
        # Random instruments for distraction
        cur.execute(
            "INSERT INTO financial_instruments (component_id, instrument_name, instrument_type) VALUES (?, ?, ?);",
            (cur.lastrowid, "ACME Corp. Class A shares", "equity")
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored."
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
