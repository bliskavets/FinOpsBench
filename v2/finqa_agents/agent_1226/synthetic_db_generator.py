import argparse
import sqlite3


def create_db(db_path: str):
    """Create a minimal SQLite database that stores warranty-related data
    necessary to compute the percent change for the question at hand.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Start fresh if the script is executed multiple times.
    cur.execute("DROP TABLE IF EXISTS warranty_stats")

    # Schema: one metric (text) measured for a specific year (integer)
    # stored as a numeric value (real).
    cur.execute(
        """
        CREATE TABLE warranty_stats (
            metric TEXT NOT NULL,
            year   INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (metric, year)
        )
        """
    )

    # Insert the two rows required to compute the change from 2011 to 2012.
    data = [
        ("accruals_for_warranties_issued", 2011, 28.0),
        ("accruals_for_warranties_issued", 2012, 42.0),
    ]
    cur.executemany(
        "INSERT INTO warranty_stats (metric, year, amount) VALUES (?, ?, ?)", data
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB containing warranty data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
