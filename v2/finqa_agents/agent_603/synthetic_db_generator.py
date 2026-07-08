import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator (basic version)
# ---------------------------------------------------------------------------
# This script creates a SQLite database that contains exactly the information
# required to answer the question about Snap-on Incorporated’s cumulative
# shareholder return.  For the *basic* version we keep the schema deliberately
# simple: a single table that stores, for each calendar year (labelled by the
# date "December 31 <YEAR>" in the original report), the cumulative return for
# Snap-on as well as the two benchmark indices that appeared in the graph.
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if it exists so we can re-run the generator idempotently.
    cur.execute("DROP TABLE IF EXISTS performance")

    cur.execute(
        """
        CREATE TABLE performance (
            calendar_year      INTEGER PRIMARY KEY,
            snap_on_return     REAL NOT NULL,
            sp500_industrials  REAL NOT NULL,
            sp500_total        REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = [
        # calendar_year, snap_on_return, sp500_industrials, sp500_total
        (2013, 100.00, 100.00, 100.00),
        (2014, 126.77, 109.83, 113.69),
        (2015, 161.15, 107.04, 115.26),
        (2016, 163.63, 127.23, 129.05),
        (2017, 169.61, 153.99, 157.22),
        (2018, 144.41, 133.53, 150.33),
    ]
    cur.executemany(
        "INSERT INTO performance (calendar_year, snap_on_return, sp500_industrials, sp500_total)\n         VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()


def generate_db(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Snap-on example")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the SQLite database to create")
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()