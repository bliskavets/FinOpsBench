import argparse
import sqlite3

"""
This script generates a **minimal** synthetic SQLite database that contains the
information required to calculate the answer to the question:
"What percent of gains were lost due to foreign currency hedges?"

Schema
------
Table: oci_component_balances
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    component_name  TEXT                -- e.g. "foreign currency translation"
    fiscal_year     INTEGER             -- e.g. 2007
    balance_million REAL                -- balance at fiscal year-end (in millions)

The answer is derived from the 2007 year-end balances for two components:
1. foreign currency translation   ->  +368.8  (millions)
2. foreign currency hedges        ->  −45.4   (millions)

The percentage of gains lost is |hedges| / translation * 100.

Note: At this stage we only create the database; higher-level tools that access
this DB will be provided in the next steps.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS oci_component_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            component_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            balance_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        # Component, Year, Balance (millions)
        ("foreign currency translation", 2006, 267.7),
        ("foreign currency translation", 2007, 368.8),
        ("foreign currency hedges", 2006, -22.6),
        ("foreign currency hedges", 2007, -45.4),
        ("unrealized gains (losses) on securities", 2006, -0.5),
        ("unrealized gains (losses) on securities", 2007, -1.9),
        (
            "unrecognized prior service cost and unrecognized (gain)/loss in actuarial assumptions",
            2006,
            -35.4,
        ),
        (
            "unrecognized prior service cost and unrecognized (gain)/loss in actuarial assumptions",
            2007,
            -31.2,
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO oci_component_balances (component_name, fiscal_year, balance_million)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for OCI components.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
