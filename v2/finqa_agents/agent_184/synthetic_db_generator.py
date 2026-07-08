import argparse
import sqlite3
import os


def create_database(db_path: str):
    # Remove existing db to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a very small schema sufficient for the task
    cur.execute(
        """
        CREATE TABLE cash_flow (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the minimal data points required to answer the question
    # All values are expressed in millions USD, exactly as in the narrative/table
    rows = [
        (2010, "cash_provided_by_ops_adj", 4505.0),
        (2010, "receivables_securitization_facility", 400.0),
        # Additional data for other years (noise / future-proofing)
        (2009, "cash_provided_by_ops_adj", 3388.0),
        (2009, "receivables_securitization_facility", 184.0),
        (2008, "cash_provided_by_ops_adj", 4060.0),
        (2008, "receivables_securitization_facility", 16.0),
    ]

    cur.executemany(
        "INSERT INTO cash_flow (year, metric, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
