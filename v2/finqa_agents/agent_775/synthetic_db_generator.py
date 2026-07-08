import argparse
import sqlite3
import os


def create_tables(conn):
    cur = conn.cursor()
    # Drop tables if they already exist so that the script is idempotent
    cur.execute("DROP TABLE IF EXISTS investing_lending_revenues")
    cur.execute("DROP TABLE IF EXISTS total_net_revenues")

    # Create table for individual revenue line items
    cur.execute(
        """
        CREATE TABLE investing_lending_revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            revenue_millions REAL NOT NULL
        )
        """
    )

    # Create table for total net revenues of the Investing & Lending segment
    cur.execute(
        """
        CREATE TABLE total_net_revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE,
            total_revenue_millions REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_tables(conn):
    # Data extracted from the scenario table
    revenue_data = [
        # year, category, revenue_millions
        (2013, "equity securities", 3930),
        (2013, "debt securities and loans", 1947),
        (2013, "other", 1141),
        (2012, "equity securities", 2800),
        (2012, "debt securities and loans", 1850),
        (2012, "other", 1241),
        (2011, "equity securities", 603),
        (2011, "debt securities and loans", 96),
        (2011, "other", 1443),
    ]

    total_revenue_data = [
        # year, total_revenue_millions
        (2013, 7018),
        (2012, 5891),
        (2011, 2142),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO investing_lending_revenues (year, category, revenue_millions) VALUES (?, ?, ?)",
        revenue_data,
    )
    cur.executemany(
        "INSERT INTO total_net_revenues (year, total_revenue_millions) VALUES (?, ?)",
        total_revenue_data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for the Investing & Lending segment question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    # Remove any existing DB at the same path to start fresh (helps during repeated executions)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
