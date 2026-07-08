import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a tiny SQLite db that contains just the numbers
    required to compute the percentage of July-2011 performance
    share value that is *not* related to post-merger services.
    """

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so that the script is idempotent
    cur.execute("DROP TABLE IF EXISTS performance_share_july2011")

    # Simple key/value table
    cur.execute(
        """
        CREATE TABLE performance_share_july2011 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,          -- e.g. 'fair_value_total', 'post_merger_related'
            amount_million REAL NOT NULL   -- numeric value expressed in millions USD
        )
        """
    )

    # Insert the two facts needed for the calculation
    rows = [
        ("fair_value_total", 8.6),  # Total fair value of the July-1-2011 grant (in $ millions)
        ("post_merger_related", 7.3),  # Portion that relates to post-merger services (in $ millions)
    ]
    cur.executemany(
        "INSERT INTO performance_share_july2011 (metric, amount_million) VALUES (?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for the finance task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
