import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a database connection to the SQLite database.
    If the file already exists it will be overwritten to guarantee a clean start.
    """
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create tables that model the asbestos-case activity for 2010."""
    cur = conn.cursor()

    # Table that stores the different activity line items reported for the year
    cur.execute(
        """
        CREATE TABLE case_activity (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            activity_type TEXT    NOT NULL,  -- e.g. start, adjustments, new, resolved, end
            label         TEXT    NOT NULL,  -- Verbose description as shown in the disclosure
            value         INTEGER NOT NULL   -- Signed integer amount
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data that correspond to the disclosure in the scenario."""
    rows = [
        ("start", "As of December 31 2009", 526),
        ("adjustments", "Case adjustments", 2),
        ("new", "New cases filed", 41),
        ("resolved", "Resolved cases", -70),  # negative because cases decreased
        ("end", "As of December 31 2010", 499),
    ]

    conn.executemany(
        "INSERT INTO case_activity (activity_type, label, value) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for asbestos case question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
