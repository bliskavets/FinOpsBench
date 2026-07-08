import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a tiny sqlite database with a summary table that contains
    the data needed to compute customer penetration for American Water’s
    total regulated businesses.
    """

    # Make sure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make script idempotent
    cur.execute("DROP TABLE IF EXISTS regulated_businesses_summary")

    # Create table.  We store population in *millions* exactly as reported so
    # that later code has to convert it to an absolute number.
    cur.execute(
        """
        CREATE TABLE regulated_businesses_summary (
            report_year INTEGER PRIMARY KEY,
            total_customers INTEGER NOT NULL,
            estimated_population_millions REAL NOT NULL
        )
        """
    )

    # Insert the single row that is relevant for the question.
    # Year: 2014, Customers: 3,219,192, Population served: 11.9 million
    cur.execute(
        "INSERT INTO regulated_businesses_summary VALUES (?,?,?)",
        (2014, 3219192, 11.9),
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for American Water example")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
