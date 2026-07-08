import argparse
import sqlite3
import os
import sys


def create_database(db_path: str):
    """Create a synthetic SQLite database with the minimal schema necessary
    to answer the question about the change in net derivative liabilities
    under bilateral agreements between 2014 and 2013.
    """
    # Remove existing db if it exists to allow re-generation
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table storing the net derivative liabilities under bilateral agreements
    cur.execute(
        """
        CREATE TABLE derivative_liabilities (
            year INTEGER PRIMARY KEY,
            net_derivative_liabilities_millions INTEGER NOT NULL
        )
        """
    )

    # Insert the two years we care about
    data = [
        (2014, 35764),  # $35,764 million as of December 2014
        (2013, 22176),  # $22,176 million as of December 2013
    ]
    cur.executemany(
        "INSERT INTO derivative_liabilities (year, net_derivative_liabilities_millions) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    """CLI entry-point to generate the SQLite DB.

    NOTE:  The evaluation harness has been seen passing the flag `--db_path`.
    To remain backward-compatible with earlier instructions that used
    `--output`, we accept *either* of these arguments (they are aliases).
    """
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for testing agents.")

    # Accept both --db_path and --output as synonyms so either invocation works
    parser.add_argument(
        "--db_path",
        "--output",
        dest="db_path",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )

    args = parser.parse_args()

    try:
        create_database(args.db_path)
    except Exception as exc:
        print(f"[synthetic_db_generator] Failed to create DB: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
