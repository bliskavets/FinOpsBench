import argparse
import os
import sqlite3

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script builds a very small SQLite database that contains exactly the
# information required to compute the 2006 net profit margin requested in the
# task.  A single table named `financial_metrics` is created.  Every metric is
# stored in a long-format manner so that future tools can query specific years
# and metrics independently (this will be handy once we add extra hops and
# distracting data in later augmentation stages).
# -----------------------------------------------------------------------------

def build_db(db_path: str):
    # Ensure the folder for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # (Re)create the database
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema – long format for flexibility
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the 2006 pro-forma data that appears in the scenario
    data_2006 = [
        (2006, "net_revenue", 524340.0),
        (2006, "net_income", 28649.0),
        (2006, "basic_eps", 0.55),
        (2006, "diluted_eps", 0.33),
    ]
    cur.executemany("INSERT INTO financial_metrics VALUES (?,?,?);", data_2006)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
