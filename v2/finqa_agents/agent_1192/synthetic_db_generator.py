import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains all numerical
# information required to compute the answer to the question:
#     "what is the net change in the balance of deferred sales in 2010?"
#
# The database purposefully resembles a small accounting sub-ledger for
# Deferred Sales Inducements (DSI).  For every year we store both the beginning
# and ending balances together with the flows that reconcile the movement.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create tables necessary for the task."""
    cur = conn.cursor()

    # Main table holding deferred sales inducement roll-forward
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS deferred_sales_inducements (
            year                     INTEGER PRIMARY KEY,
            balance_begin            REAL NOT NULL,
            sales_inducements_def    REAL NOT NULL,
            amortization_income      REAL NOT NULL,
            amortization_unlock      REAL NOT NULL,
            balance_end              REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows reproducing the excerpt of the note."""
    data_rows = [
        # year, begin, deferred, amort_income, amort_unlock, end
        (2009, 553, 59,  -105, -69,  438),
        (2010, 438, 31,   -8,  -2,   459),
        (2011, 459, 20,  -17, -28,   434),
    ]

    conn.executemany(
        """
        INSERT OR REPLACE INTO deferred_sales_inducements
            (year, balance_begin, sales_inducements_def,
             amortization_income, amortization_unlock, balance_end)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        data_rows,
    )
    conn.commit()


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the DSI task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output path for the sqlite database file.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()