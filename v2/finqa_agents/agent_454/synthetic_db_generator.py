import argparse
import sqlite3

# Data derived from the scenario description. Only the columns that are
# strictly required to compute the final answer are stored.
BERTH_ROWS = [
    # year, global_berths, rccl_berths
    (2009, 363000, 84050),
    (2010, 391000, 92300),
    (2011, 412000, 92650),
    (2012, 425000, 98650),
    (2013, 432000, 98750),
]

def build_database(db_path: str):
    """Create a SQLite database containing berth statistics.

    Table: berth_statistics
        year INTEGER PRIMARY KEY
        global_berths INTEGER  -- weighted-average supply of berths marketed globally
        rccl_berths   INTEGER  -- Royal Caribbean Cruises Ltd. total berths
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS berth_statistics (
            year INTEGER PRIMARY KEY,
            global_berths INTEGER NOT NULL,
            rccl_berths   INTEGER NOT NULL
        );
        """
    )

    # Clear any existing data to make the script idempotent
    cur.execute("DELETE FROM berth_statistics;")

    # Insert synthetic rows
    cur.executemany(
        "INSERT INTO berth_statistics (year, global_berths, rccl_berths) VALUES (?, ?, ?);",
        BERTH_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for berth statistics")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()