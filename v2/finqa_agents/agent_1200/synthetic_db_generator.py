import argparse
import sqlite3
from pathlib import Path


def create_db(path: Path):
    """Create an SQLite database with the minimal schema needed to answer the question.

    The question asks for the debt-to-assets leverage ratio of ElderTrust at the time of
    its purchase.  To compute this ratio we need, for ElderTrust, the total assets
    acquired and the total liabilities assumed.  A single table – `acquisitions` – is
    sufficient.

    Table: acquisitions
        id                        INTEGER PRIMARY KEY AUTOINCREMENT
        target_name               TEXT            -- e.g. 'ElderTrust'
        acquisition_date          TEXT            -- ISO-8601 date
        total_assets_acquired_mil REAL            -- in millions
        total_liabilities_mil     REAL            -- in millions
    """

    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Start with a clean slate so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS acquisitions")

    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_name TEXT NOT NULL,
            acquisition_date TEXT NOT NULL,
            total_assets_acquired_mil REAL NOT NULL,
            total_liabilities_mil REAL NOT NULL
        )
        """
    )

    # Insert the ElderTrust deal – the only row strictly required for the base task.
    cur.execute(
        """
        INSERT INTO acquisitions (
            target_name,
            acquisition_date,
            total_assets_acquired_mil,
            total_liabilities_mil
        ) VALUES (?, ?, ?, ?)
        """,
        (
            "ElderTrust",
            "2004-02-05",
            195.0,  # Total assets acquired (in millions)
            85.0    # Total liabilities assumed (in millions)
        ),
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
