import argparse
import sqlite3
import os


def create_performance_share_units_table(conn):
    """Create table to store performance share unit information."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS performance_share_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            shares INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            vested_status TEXT
        );
        """
    )
    conn.commit()


def populate_sample_data(conn):
    """Insert the synthetic rows necessary to answer the target question."""
    data = [
        ("outstanding at january 1 2011 (non-vested)", 556186, 2011, "non-vested"),
        ("granted (2011)", 354660, 2011, "non-vested"),
        ("vesting and transfer of ownership to recipients", -136058, 2011, "vested"),
        ("outstanding at december 31 2011 (non-vested)", 774788, 2011, "non-vested"),
    ]
    conn.executemany(
        """
        INSERT INTO performance_share_units (description, shares, fiscal_year, vested_status)
        VALUES (?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()

    # Ensure directory for the DB exists
    db_path = args.output
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # (Re)create the database from scratch each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_performance_share_units_table(conn)
        populate_sample_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
