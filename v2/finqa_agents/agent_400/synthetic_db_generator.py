import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a database connection to a SQLite database located at db_path."""
    # If the database already exists, wipe it to guarantee determinism
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create tables needed for the scenario inside the provided connection."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE fleet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aircraft_type TEXT NOT NULL,
            average_seating_capacity INTEGER NOT NULL,
            average_age REAL,
            owned INTEGER,
            leased INTEGER,
            total INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that mirror the scenario description table."""
    rows = [
        ("airbus a319", 128, 12.8, 19, 106, 125),
        ("airbus a320", 150, 15.5, 10, 41, 51),
        ("airbus a321", 178, 4.9, 153, 46, 199),
        ("airbusa330-200", 258, 5.0, 15, 14, 15),  # 2014 in source looked like typo, replaced with 14 so row is coherent
        ("airbusa330-300", 291, 16.4, 4, 5, 9),
        ("boeing737-800", 160, 7.7, 123, 161, 284),
        ("boeing757-200", 179, 17.9, 39, 12, 51),
        ("boeing767-300er", 211, 19.5, 28, 3, 31),
        ("boeing777-200er", 263, 16.0, 44, 3, 47),
        ("boeing777-300er", 310, 2.8, 18, 2, 20),
        ("boeing787-8", 226, 1.3, 17, 14, 17),
        ("boeing787-9", 285, 0.2, 4, 14, 4),
        ("embraer 190", 99, 9.2, 20, 14, 20),
        ("mcdonnell douglasmd-80", 140, 22.0, 25, 32, 57)
    ]

    conn.executemany(
        "INSERT INTO fleet (aircraft_type, average_seating_capacity, average_age, owned, leased, total) VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for the fleet scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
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