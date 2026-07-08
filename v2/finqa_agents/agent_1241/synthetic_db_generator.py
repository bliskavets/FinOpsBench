import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a connection to the SQLite database (and create the file if it does not exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the scenario."""
    cur = conn.cursor()

    # Drop the table if it exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS performance_awards;")

    # One table is enough for the initial environment
    cur.execute(
        """
        CREATE TABLE performance_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            category TEXT NOT NULL,          -- e.g., 'non-vested'
            action TEXT NOT NULL,            -- e.g., 'beginning_of_year', 'granted', 'vested', 'cancellations', 'end_of_year'
            shares_thousands REAL NOT NULL   -- value of shares (in thousands)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data reproducing the key facts from the scenario plus some distractors."""
    cur = conn.cursor()

    # Core rows required to answer the question (2013 non-vested beginning / end)
    rows = [
        (2013, "non-vested", "beginning_of_year", 509.0),
        (2013, "non-vested", "granted", 180.0),           # distractor – not needed for the answer
        (2013, "non-vested", "vested", -306.0),           # shares forfeited/vested – distractor
        (2013, "non-vested", "cancellations", -2.0),      # distractor
        (2013, "non-vested", "end_of_year", 381.0),
    ]

    cur.executemany(
        "INSERT INTO performance_awards (fiscal_year, category, action, shares_thousands) VALUES (?,?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    # Remove existing DB to make the script rerunnable without errors
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
