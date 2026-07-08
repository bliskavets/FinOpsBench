import argparse
import sqlite3
import os


def create_synthetic_db(db_path: str):
    """Creates a minimal SQLite database that contains exactly the
    information required to answer the question:
        * number of containerboard mills the company owns
        * number of corrugated manufacturing operations the company owns
    The information is stored in a key-value table called `company_overview`.
    """

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean slate
    cur.execute("DROP TABLE IF EXISTS company_overview")

    # Key-value table. `key` is unique; `value` is integer.
    cur.execute(
        """
        CREATE TABLE company_overview (
            key TEXT PRIMARY KEY,
            value INTEGER NOT NULL
        )
        """
    )

    # Insert the only two facts we need for the basic environment
    data = [
        ("containerboard_mills", 4),
        ("corrugated_manufacturing_operations", 44),
    ]
    cur.executemany("INSERT INTO company_overview (key, value) VALUES (?, ?)", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for basic environment")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_synthetic_db(args.output)
