import argparse
import sqlite3
from datetime import datetime


def create_db(path: str):
    """Create a minimal synthetic finance database containing the note issuances
    relevant to the scenario. The database consists of one table – issuances –
    that stores every note (cat-bond) issuance. Amounts are stored in thousands
    of dollars, matching the wording of the scenario.
    """

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop if exists (idempotent for reruns)
    cur.execute("DROP TABLE IF EXISTS issuances")

    cur.execute(
        """
        CREATE TABLE issuances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer          TEXT NOT NULL,
            issue_date      TEXT NOT NULL,   -- ISO date YYYY-MM-DD
            amount_thousand INTEGER NOT NULL,
            instrument_type TEXT NOT NULL,
            series_name     TEXT
        )
        """
    )

    # The three issuances mentioned in the scenario
    data = [
        ("Kilimanjaro Re Ltd.", "2014-04-24", 450000, "notes", "Series 2014-1"),
        ("Kilimanjaro Re Ltd.", "2014-11-18", 500000, "notes", "Series 2014-2"),
        ("Kilimanjaro Re Ltd.", "2015-12-01", 625000, "notes", "Series 2015-1"),
    ]

    cur.executemany(
        """
        INSERT INTO issuances (issuer, issue_date, amount_thousand, instrument_type, series_name)
        VALUES (?, ?, ?, ?, ?)
        """,
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()