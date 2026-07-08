import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create the synthetic finance database containing facility information."""
    # If the DB already exists, remove it – we want a fresh build every time
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: facilities
    # ------------------------------------------------------------------
    # Columns:
    #   id       – surrogate primary key
    #   segment  – name of the business segment
    #   owned    – number of facilities owned by the company in the segment
    #   leased   – number of facilities leased by the company in the segment
    #   total    – total number of facilities in the segment (owned + leased)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            owned   INTEGER NOT NULL,
            leased  INTEGER NOT NULL,
            total   INTEGER NOT NULL
        );
        """
    )

    # Seed data reflecting the scenario
    facilities_data = [
        ("corrugated packaging", 112, 61, 173),
        ("consumer packaging", 84, 55, 139),
        # According to the narrative, corporate & regional offices total 10 with 10 leased; that keeps the grand total consistent
        ("corporate and significant regional offices", 0, 10, 10),
        ("total", 196, 126, 322),
    ]

    cur.executemany(
        "INSERT INTO facilities (segment, owned, leased, total) VALUES (?,?,?,?);",
        facilities_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=False,
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
