import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: str):
    """Create a minimal SQLite database that stores operating profit figures
    for the Electronic Systems segment for the years 2008–2010. The schema is
    intentionally simple at this stage – one table is enough to answer the
    current question. More complexity will be added in the augmented version.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (re-generating the DB should be idempotent)
    cur.execute("DROP TABLE IF EXISTS segment_financials")

    # Simple table capturing year, segment, metric and numeric value (in millions)
    cur.execute(
        """
        CREATE TABLE segment_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            segment TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL    -- stored in millions
        )
        """
    )

    # Insert the operating profit figures from the scenario
    data = [
        (2010, "Electronic Systems", "operating_profit", 1712.0),
        (2009, "Electronic Systems", "operating_profit", 1660.0),
        (2008, "Electronic Systems", "operating_profit", 1583.0),
    ]
    cur.executemany(
        "INSERT INTO segment_financials (year, segment, metric, value) VALUES (?,?,?,?)",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
