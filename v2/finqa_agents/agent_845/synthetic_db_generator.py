import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    """Create the tables needed for the scenario."""
    cur = conn.cursor()
    # One table is enough for this simple scenario, but it can be expanded later
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue_changes (
            item TEXT PRIMARY KEY,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the values necessary for solving the task."""
    data = [
        ("2010_net_revenue", 555.3),
        ("volume/weather", -4.5),   # the sign is important for the ratio
        ("transmission_equalization", 4.5),
        ("other", -0.4),
        ("2011_net_revenue", 554.9),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO net_revenue_changes (item, amount)
        VALUES (?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the output SQLite database file.")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()