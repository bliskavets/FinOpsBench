import argparse
import os
import sqlite3


def create_tables(conn: sqlite3.Connection):
    """Create the minimal set of tables needed for the scenario."""
    cur = conn.cursor()

    # Table storing operating lease obligations, amounts are in millions USD
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_lease_obligations (
            period TEXT PRIMARY KEY,        -- e.g. '2010', '2011', …, 'total'
            amount_millions REAL NOT NULL   -- numeric value in millions
        )
        """
    )

    # (Optional) A capital lease table is created for completeness even though it
    # is not strictly required for answering the current question.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_lease_obligations (
            period TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the tables with the synthetic figures from the disclosure."""
    cur = conn.cursor()

    # Insert operating lease data
    operating_rows = [
        ("2010", 165),
        ("2011", 140),
        ("2012", 121),
        ("2013", 102),
        ("2014", 84),
        ("later_years", 313),
        ("total", 909),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO operating_lease_obligations (period, amount_millions) VALUES (?, ?)",
        operating_rows,
    )

    # Capital lease figures (only a few rows needed for completeness)
    capital_rows = [
        ("2010", 46),
        ("2011", 45),
        ("2012", 58),
        ("2013", 44),
        ("2014", 44),
        ("later_years", 466),
        ("total", 703),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO capital_lease_obligations (period, amount_millions) VALUES (?, ?)",
        capital_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance DB for the Marathon lease scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    # Remove existing DB if it exists to avoid stale data
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()