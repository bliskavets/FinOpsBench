import argparse
import sqlite3
from datetime import datetime

"""
This script creates a minimal SQLite database that contains just enough
information to correctly answer the sample question:

    "What portion of the net notional value of commodity derivatives is related
     to agricultural inputs?"

The relevant data lives in a single table `commodity_derivatives` with the
following columns:

    id                INTEGER PRIMARY KEY
    report_date       TEXT    -- ISO-8601 date of the disclosure
    net_notional      REAL    -- Total net notional value (in millions)
    ag_inputs         REAL    -- Portion related to agricultural inputs (in millions)
    energy_inputs     REAL    -- Portion related to energy inputs (in millions)

Only one row is strictly necessary for the baseline environment, but extra rows
for other dates are harmless.  The augmented version (step 5) will expand on
this.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commodity_derivatives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            net_notional REAL NOT NULL,
            ag_inputs REAL NOT NULL,
            energy_inputs REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    """Insert the single disclosure provided in the scenario text."""
    cur = conn.cursor()

    # Provided figures – all numbers are in millions.
    disclosure = {
        "report_date": "2018-05-27",
        "net_notional": 238.8,
        "ag_inputs": 147.9,
        "energy_inputs": 90.9,
    }

    cur.execute(
        """
        INSERT INTO commodity_derivatives (report_date, net_notional, ag_inputs, energy_inputs)
        VALUES (:report_date, :net_notional, :ag_inputs, :energy_inputs);
        """,
        disclosure,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    insert_seed_data(conn)

    conn.close()


if __name__ == "__main__":
    main()
