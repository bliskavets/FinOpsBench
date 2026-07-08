import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    # Ensure the directory for the database exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the tables necessary for modelling new site acquisitions/ constructions."""
    cursor = conn.cursor()

    # Drop the table if it exists to allow re-runs of the generator.
    cursor.execute("DROP TABLE IF EXISTS new_sites;")

    cursor.execute(
        """
        CREATE TABLE new_sites (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            geography   TEXT    NOT NULL,  -- 'domestic' or 'international'
            count       INTEGER NOT NULL   -- number of sites acquired or constructed
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the information extracted from the scenario."""
    cursor = conn.cursor()

    # Data taken from the provided table in the scenario description.
    data_rows = [
        # year, geography, count
        (2010, "domestic", 947),
        (2010, "international", 6865),
        (2009, "domestic", 528),
        (2009, "international", 3022),
        (2008, "domestic", 160),
        (2008, "international", 801),
    ]

    cursor.executemany(
        "INSERT INTO new_sites (year, geography, count) VALUES (?, ?, ?);",
        data_rows,
    )
    conn.commit()


def main(output_path: str):
    conn = create_connection(output_path)
    create_tables(conn)
    populate_data(conn)
    conn.close()
    print(f"Synthetic finance database created at {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for agentic environment.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be created.")
    args = parser.parse_args()

    main(args.output)