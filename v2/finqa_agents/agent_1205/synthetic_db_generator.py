import argparse
import sqlite3
from pathlib import Path

# ------------------------------
# Synthetic DB generator (simple version)
# ------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""
    cur = conn.cursor()
    # Remove old table if it exists so that the generator is idempotent
    cur.execute("DROP TABLE IF EXISTS hedges")

    cur.execute(
        """
        CREATE TABLE hedges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            value_millions REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the database with the rows needed to answer the question."""
    data = [
        # year, category, value (in millions)
        (2013, "hedges of loans and lending-related commitments", -142),
        (2013, "cva and hedges of cva", -130),
        (2012, "hedges of loans and lending-related commitments", -163),
        (2012, "cva and hedges of cva", 127),
        (2011, "hedges of loans and lending-related commitments", -32),
        (2011, "cva and hedges of cva", -769),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO hedges (year, category, value_millions) VALUES (?, ?, ?)", data
    )
    conn.commit()


def main(output_path: str):
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for hedges analysis question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    main(args.output)
