import argparse
import sqlite3
from pathlib import Path

def create_tables(conn):
    cur = conn.cursor()
    # Table to store segment meta-information
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Table to store the net sales (in millions) of the segment by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_net_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            net_sales_millions REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    # Table to store what share (in percent) the segment represented of total consolidated sales
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_consolidated_share (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            share_percent REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )
    conn.commit()


def populate_data(conn):
    cur = conn.cursor()

    # Insert the single segment we are modelling
    cur.execute("INSERT OR IGNORE INTO segments (name) VALUES (?)", (
        "Enterprise Mobility Solutions",
    ))
    conn.commit()

    # Retrieve the generated segment_id
    cur.execute("SELECT id FROM segments WHERE name = ?", (
        "Enterprise Mobility Solutions",
    ))
    segment_id = cur.fetchone()[0]

    # Financial data sourced from the original scenario (values are in millions)
    net_sales_records = [
        (segment_id, 2009, 7008.0),
        (segment_id, 2008, 8093.0),
        (segment_id, 2007, 7729.0),
    ]

    share_records = [
        (segment_id, 2009, 32.0),  # 32%
        (segment_id, 2008, 27.0),  # 27%
        (segment_id, 2007, 21.0),  # 21%
    ]

    # Insert rows
    cur.executemany(
        "INSERT INTO segment_net_sales (segment_id, year, net_sales_millions) VALUES (?,?,?)",
        net_sales_records,
    )
    cur.executemany(
        "INSERT INTO segment_consolidated_share (segment_id, year, share_percent) VALUES (?,?,?)",
        share_records,
    )
    conn.commit()


def generate_db(output_path: Path):
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove the DB if it already exists to start fresh
    if output_path.exists():
        output_path.unlink()

    # Connect and create tables / populate data
    conn = sqlite3.connect(str(output_path))
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()