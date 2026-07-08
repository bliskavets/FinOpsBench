import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal synthetic SQLite database that mirrors the table data
contained in the scenario.  Only the information necessary for answering the
question is stored.  The schema is intentionally simple – a single table holding
instrument/date/value triples.

Table: stock_performance
-------------------------------------------------------------
| instrument   TEXT  | date TEXT (ISO YYYY-MM-DD) | value REAL |
-------------------------------------------------------------

For convenience, the dates appearing in the scenario are kept in the original
MM/DD/YYYY format.  (Using TEXT keeps us independent from SQLite date parsing.)
"""

def build_database(db_path: Path):
    # Connect (this will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script can be re-run idempotently
    cur.execute("DROP TABLE IF EXISTS stock_performance")

    # Create the table
    cur.execute(
        """
        CREATE TABLE stock_performance (
            instrument TEXT NOT NULL,
            date       TEXT NOT NULL,
            value      REAL NOT NULL,
            PRIMARY KEY (instrument, date)
        )
        """
    )

    # Populate rows directly from the scenario's table
    rows = [
        ("american airlines group inc .", "12/9/2013", 100),
        ("american airlines group inc .", "12/31/2013", 103),
        ("american airlines group inc .", "12/31/2014", 219),
        ("amex airline index", "12/9/2013", 100),
        ("amex airline index", "12/31/2013", 102),
        ("amex airline index", "12/31/2014", 152),
        ("s&p 500", "12/9/2013", 100),
        ("s&p 500", "12/31/2013", 102),
        ("s&p 500", "12/31/2014", 114),
    ]

    cur.executemany(
        "INSERT INTO stock_performance (instrument, date, value) VALUES (?, ?, ?)", rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        "-o",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
