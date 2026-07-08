import argparse
import sqlite3

# ----------------------------------------------------------------------------
# Synthetic DB generator for the financial scenario                           
# ----------------------------------------------------------------------------
# The database is intentionally kept minimal at this stage – it contains only
# the information necessary to answer the question about the share of
# "recurring leasing costs" in total recurring capital expenditures for 2007.
#
# A single table – capital_expenditures – is enough.  Each record represents a
# particular expenditure category for a given year.  Amounts are stored as
# REAL (floating-point) values in US dollars.
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create table structure."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that mirror the figures from the report."""
    data = [
        # year, category, amount (USD)
        (2007, "recurring tenant improvements", 45296.0),
        (2007, "recurring leasing costs", 32238.0),
        (2007, "building improvements", 8402.0),
        (2007, "totals", 85936.0),
        (2006, "recurring tenant improvements", 41895.0),
        (2006, "recurring leasing costs", 32983.0),
        (2006, "building improvements", 8122.0),
        (2006, "totals", 83000.0),
        (2005, "recurring tenant improvements", 60633.0),
        (2005, "recurring leasing costs", 33175.0),
        (2005, "building improvements", 15232.0),
        (2005, "totals", 109040.0),
    ]

    conn.executemany(
        "INSERT INTO capital_expenditures (year, category, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for the financial scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)

    print(f"Synthetic database created at {args.output}")