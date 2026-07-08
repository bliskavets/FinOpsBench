import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic Database Generator
# -----------------------------------------------------------------------------
# This script builds the minimal SQLite database that will later be used by the
# tools to answer the financial question.  It focuses only on the data that are
# strictly necessary for computing the required ratio of wholesale
# lending-related commitments in 2010 compared with 2009.
# -----------------------------------------------------------------------------

def build_database(db_path: str):
    """Create the SQLite database and populate it with synthetic data."""
    # Ensure the folder for the DB exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency)
    cur.execute("DROP TABLE IF EXISTS wholesale_commitments")

    # Create the table.  We store the commitment amount in billions of USD.
    cur.execute(
        """
        CREATE TABLE wholesale_commitments (
            year INTEGER PRIMARY KEY,
            amount_billion REAL
        )
        """
    )

    # Insert the two rows needed for the computation.
    data = [
        (2010, 346.1),  # 2010 wholesale lending-related commitments (in billions USD)
        (2009, 347.2),  # 2009 wholesale lending-related commitments (in billions USD)
    ]
    cur.executemany("INSERT INTO wholesale_commitments VALUES (?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic finance DB generator")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()