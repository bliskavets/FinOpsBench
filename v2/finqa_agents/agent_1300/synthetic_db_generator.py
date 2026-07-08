import argparse
import os
import sqlite3

"""
Synthetic Database Generator (baseline version)
------------------------------------------------
Creates a simple SQLite database that contains the minimum set of data
needed to answer the question:
    "What percentage of total net sales were comprised of food and ingredients in 2005?"

DB file (default name: synthetic_finance.db) schema:
    segment_sales(
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        segment_name    TEXT    NOT NULL,
        fiscal_year     INTEGER NOT NULL,
        net_sales_mn    INTEGER NOT NULL    -- value in millions of USD
    )

Only the rows strictly required for the computation are inserted.  Extra
rows (e.g., additional segments or years) will be introduced later in the
augmented generator.
"""


def build_database(db_path: str):
    # Remove existing DB if any to start clean
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE segment_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            net_sales_mn INTEGER NOT NULL
        );
        """
    )

    # Insert minimal data for fiscal year 2005
    rows = [
        ("Consumer Foods", 2005, 6598),
        ("Food and Ingredients", 2005, 2986),
        ("Trading and Merchandising", 2005, 1224),
        ("International Foods", 2005, 576),
        ("Total", 2005, 11384),
    ]

    cur.executemany(
        "INSERT INTO segment_sales (segment_name, fiscal_year, net_sales_mn) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
