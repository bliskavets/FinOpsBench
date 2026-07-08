import sqlite3
import argparse
from datetime import date


def create_database(db_path: str):
    """Creates a minimal SQLite database with note issuances information needed to
    answer the question about the total value of Kilimanjaro notes issued
    between 2014 and 2017 (amounts expressed in thousands)."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so generator can be re-run idempotently
    cur.execute("DROP TABLE IF EXISTS note_issuances")

    cur.execute(
        """
        CREATE TABLE note_issuances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer TEXT NOT NULL,
            issue_date TEXT NOT NULL,        -- ISO format yyyy-mm-dd
            notes_series TEXT,
            amount_thousand INTEGER NOT NULL -- monetary amount in thousands
        )
        """
    )

    # Populate the table with the exact figures derived from the scenario.
    issuances = [
        ("Kilimanjaro", "2014-04-24", "Series 2014-1", 450000),
        ("Kilimanjaro", "2014-11-18", "Series 2014-2", 500000),
        ("Kilimanjaro", "2015-12-01", "Series 2015-1", 625000),
        ("Kilimanjaro", "2017-04-13", "Series 2017-1", 950000),
        ("Kilimanjaro", "2017-04-13", "Series 2017-2", 300000),
    ]

    cur.executemany(
        """
        INSERT INTO note_issuances (issuer, issue_date, notes_series, amount_thousand)
        VALUES (?, ?, ?, ?)
        """,
        issuances,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Kilimanjaro notes example.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_database(args.output)
