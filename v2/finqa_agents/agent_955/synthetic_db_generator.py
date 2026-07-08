import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_NAME = "synthetic_finance.db"


def build_database(db_path: Path):
    """Create the SQLite database and populate it with minimal data needed for the task.

    The problem only requires the industry segment operating profits for 2004 and 2005
    (and optionally other years). We model the data in a single table called
    `financial_metrics` with columns:
        id      – autoincrement primary key
        metric  – name of the metric (text)
        year    – calendar year (integer)
        value   – numeric value in millions (real)
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create the table if it already exists so that rerunning the script produces
    # a fresh deterministic database.
    cur.execute("DROP TABLE IF EXISTS financial_metrics")

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        )
        """
    )

    # Populate with the required rows. The values are taken from the scenario’s table
    # (unit: millions of USD)
    data = [
        ("industry segment operating profits", 2004, 1703.0),
        ("industry segment operating profits", 2005, 1622.0),
        ("industry segment operating profits", 2006, 2074.0),  # not strictly necessary but harmless
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (metric, year, value) VALUES (?,?,?)", data
    )

    conn.commit()
    conn.close()

    print(f"Database created at {db_path} with {len(data)} rows.")


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the financial scenario."
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_NAME,
        help="Path where the SQLite database will be saved.",
    )

    args = parser.parse_args()
    db_path = Path(args.output)

    # Ensure parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
