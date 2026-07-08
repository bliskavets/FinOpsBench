import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal SQLite database containing company net revenue figures.

    The table structure is designed only for what is needed to answer the target
    question: the net change in net revenue from 2009 to 2010.
    """

    # Remove the database file if it already exists to ensure fresh generation
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a table for annual net revenue figures (amounts in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS annual_net_revenue (
            year INTEGER PRIMARY KEY,
            net_revenue_millions INTEGER NOT NULL
        );
        """
    )

    # Insert the two records required for the question
    data = [
        (2009, 4694),  # 2009 net revenue
        (2010, 5051),  # 2010 net revenue
    ]
    cur.executemany(
        "INSERT INTO annual_net_revenue (year, net_revenue_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for financial scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()