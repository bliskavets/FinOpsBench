import argparse
import sqlite3

# --------------------------------------------------------------------------------------
# Synthetic Database Generator (Step 2)
# --------------------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains just enough information
# to calculate the percentage change in the balance of redeemable non-controlling
# interests between 2010 and 2011.  In later steps we will extend this database to make
# the environment harder.  For now we keep only the essentials.
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the tables required for the scenario."""
    cur = conn.cursor()

    # A single table holding the year-end balance of redeemable non-controlling interest.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redeemable_non_controlling_interest (
            year INTEGER PRIMARY KEY,
            balance_at_december31 REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data based on the scenario description."""
    data = [
        (2010, 68.1),  # balance at December 31, 2010 (in millions)
        (2011, 70.3),  # balance at December 31, 2011 (in millions)
        (2012, 80.8),  # 2012 value (not required for the answer, but added for realism)
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO redeemable_non_controlling_interest (year, balance_at_december31) VALUES (?, ?);",
        data,
    )
    conn.commit()


def build_database(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
