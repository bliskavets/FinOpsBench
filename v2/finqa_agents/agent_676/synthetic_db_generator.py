import argparse
import sqlite3
import os

"""
This script creates a **minimal** SQLite database that contains exactly the
information required to answer the question in the current (non-augmented)
setting.  The goal of this first version is simplicity – complexity will be
introduced later in the augmented generator.

Schema (v1)
-----------
Table: property_equipment_2017
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    category    TEXT UNIQUE            -- e.g. "trucks and equipment"
    amount      REAL                   -- numeric amount in millions USD
    note        TEXT                   -- free-form text (optional)

Only seven rows are inserted – the same figures that appear in the original
markdown table included in the scenario description.
"""

def create_conn(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        DROP TABLE IF EXISTS property_equipment_2017;
        
        CREATE TABLE property_equipment_2017 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE NOT NULL,
            amount   REAL NOT NULL,
            note     TEXT
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    rows = [
        ("trucks and equipment", 350.0, None),
        ("landfill", 330.0, None),
        ("containers", 160.0, None),
        ("facilities and other", 150.0, None),
        ("property and equipment received during 2017", 990.0, None),
        ("proceeds from sales of property and equipment", -15.0, "negative represents proceeds"),
        (
            "property and equipment received net of proceeds during 2017",
            975.0,
            "computed value included in disclosure",
        ),
    ]

    conn.executemany(
        "INSERT INTO property_equipment_2017 (category, amount, note) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for v1 scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be stored")
    args = parser.parse_args()

    conn = create_conn(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()