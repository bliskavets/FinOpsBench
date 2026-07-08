import argparse
import sqlite3
import os


def create_synthetic_db(db_path: str):
    """Create a minimal SQLite DB that contains the information needed to answer
    the question: "What is the highest revenue observed in this period?".

    The table is intentionally simple for the initial version – one table with
    financial figures for the three years mentioned in the scenario.
    """

    # Remove existing DB to start clean (useful if script is re-run)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a single table that stores yearly financials
    cur.execute(
        """
        CREATE TABLE financials (
            year                INTEGER PRIMARY KEY,
            revenue             INTEGER NOT NULL,
            operating_income    INTEGER,
            operating_margin    REAL
        );
        """
    )

    # Insert the rows extracted from the scenario’s table
    sample_rows = [
        (2011, 4501, 448, 10.0),
        (2010, 2111, 234, 11.1),
        (2009, 1267, 203, 16.0),
    ]

    cur.executemany(
        "INSERT INTO financials (year, revenue, operating_income, operating_margin) VALUES (?, ?, ?, ?);",
        sample_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()

    create_synthetic_db(args.output)
