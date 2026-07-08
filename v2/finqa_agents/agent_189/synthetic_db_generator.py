import argparse
import sqlite3
import os

"""
This script creates a very small synthetic SQLite database that
captures the contractual-obligation figures needed to answer the
question "what portion of the total contractual obligations are related
to long-term debt?".

The schema is intentionally minimal for the *initial* environment –
just one table that stores each obligation category along with its
aggregate amount (in millions of dollars).  Later, in the augmented
version, additional structure and data complexity will be introduced.
"""

def create_db(db_path: str) -> None:
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow repeatable runs
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")

    # Single table for the initial environment
    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            category TEXT PRIMARY KEY,
            amount   REAL        -- stored in millions of dollars
        )
        """
    )

    # Data extracted from the scenario's table (amounts in millions)
    data = [
        ("long-term debt",                    4385.5),
        ("interest",                          1137.6),
        ("operating leases",                   226.6),
        ("data processing and maintenance",    246.7),
        ("other contractual obligations",      100.7),
        ("total",                             6097.1),
    ]

    cur.executemany(
        "INSERT INTO contractual_obligations (category, amount) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic contractual obligations database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
