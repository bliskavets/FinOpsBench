import argparse
import sqlite3
import os


def create_connection(db_file: str):
    """ create a database connection to the SQLite database """
    conn = sqlite3.connect(db_file)
    return conn


def create_table(conn):
    sql_create_income_tax_table = """
    CREATE TABLE IF NOT EXISTS income_tax_analysis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        item TEXT NOT NULL,
        value REAL NOT NULL
    );
    """
    cur = conn.cursor()
    cur.execute(sql_create_income_tax_table)
    conn.commit()


def populate_table(conn):
    """Insert the necessary synthetic rows for the scenario"""
    rows = [
        # (year, item, value)
        (2011, "statutory rate applied to income from continuing operations before income taxes", 35),
        (2012, "statutory rate applied to income from continuing operations before income taxes", 35),
        (2011, "effects of foreign operations including foreign tax credits", 6),
        (2012, "effects of foreign operations including foreign tax credits", 18),
        (2011, "change in permanent reinvestment assertion", 5),
        (2012, "change in permanent reinvestment assertion", 2014),
        (2011, "adjustments to valuation allowances", 14),
        (2012, "adjustments to valuation allowances", 21),
        (2011, "tax law changes", 1),
        (2012, "tax law changes", 2014),
        (2011, "effective income tax rate on continuing operations", 61),
        (2012, "effective income tax rate on continuing operations", 74),
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO income_tax_analysis (year, item, value) VALUES (?, ?, ?);", rows)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the finance scenario")
    parser.add_argument("--output", required=True, help="Path where the sqlite database will be saved")
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_table(conn)
        populate_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()