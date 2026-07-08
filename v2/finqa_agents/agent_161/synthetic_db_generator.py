import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a minimal synthetic SQLite database that contains the data
    required to answer the question about the percentage of professional fees
    in 2013 re-organization costs."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reorganization_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            category        TEXT    NOT NULL,
            amount_millions REAL    NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Data insertion – only what is strictly necessary for the task.
    # ------------------------------------------------------------------
    data_2013 = [
        (2013, "labor-related deemed claim", 1733),
        (2013, "aircraft and facility financing renegotiations and rejections", 320),
        (2013, "fair value of conversion discount", 218),
        (2013, "professional fees", 199),
        (2013, "other", 170),
        (2013, "total reorganization items net", 2640),  # convenience row
    ]

    cur.executemany(
        """INSERT INTO reorganization_items (year, category, amount_millions)
            VALUES (?, ?, ?);""",
        data_2013,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    # Ensure parent directory exists
    db_file.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_file)
