import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create the SQLite database that stores future minimum rental payments
    for lease obligations.  Only the minimal schema and rows required to solve
    the posed question are inserted.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_future_payments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company         TEXT NOT NULL,
            period_label    TEXT NOT NULL,   -- e.g. "2018" or "2022 - thereafter"
            amount_millions REAL NOT NULL,   -- numeric value, millions of USD
            as_of_year      INTEGER NOT NULL -- snapshot year (e.g. 2016)
        );
        """
    )

    # ------------------------------------------------------------------
    # Data insertion (values taken from the scenario description)
    # ------------------------------------------------------------------
    rows = [
        ("The Goldman Sachs Group, Inc.", "2017",               290.0, 2016),
        ("The Goldman Sachs Group, Inc.", "2018",               282.0, 2016),
        ("The Goldman Sachs Group, Inc.", "2019",               238.0, 2016),
        ("The Goldman Sachs Group, Inc.", "2020",               206.0, 2016),
        ("The Goldman Sachs Group, Inc.", "2021",               159.0, 2016),
        ("The Goldman Sachs Group, Inc.", "2022 - thereafter",  766.0, 2016),
        # Although TOTAL could be derived, we store it explicitly because the
        # later solution logic will rely on retrieving it.
        ("The Goldman Sachs Group, Inc.", "total",             1941.0, 2016),
    ]

    cur.executemany(
        """
        INSERT INTO lease_future_payments (company, period_label, amount_millions, as_of_year)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for future rental payments.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    db_file = Path(args.output)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_file)
