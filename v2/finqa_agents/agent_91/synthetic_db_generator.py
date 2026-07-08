import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator for the financial scenario
------------------------------------------------------
This generator creates a minimal SQLite database that contains just enough
information to solve the question:
    "What would be the total common stock par value if all authorized shares were outstanding?"

Schema
------
stock_authorization (
    id                INTEGER PRIMARY KEY,
    stock_type        TEXT    -- e.g., 'common', 'preferred'
    authorized_shares INTEGER -- total number of shares the company is allowed to issue
    par_value         REAL    -- par value per share in dollars (NULL for no-par stock)
)

Only two rows are inserted – one for common stock and one for preferred stock –
based on the scenario description.
"""

COMMON_AUTHORIZED_SHARES = 525_000_000
COMMON_PAR_VALUE = 0.25
PREFERRED_AUTHORIZED_SHARES = 25_000_000
PREFERRED_PAR_VALUE = None  # Preferred stock is without par value in the scenario

def create_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect and create schema
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Drop table if it exists to allow re-generation
        cur.execute("DROP TABLE IF EXISTS stock_authorization;")
        cur.execute(
            """
            CREATE TABLE stock_authorization (
                id INTEGER PRIMARY KEY,
                stock_type TEXT NOT NULL,
                authorized_shares INTEGER NOT NULL,
                par_value REAL
            );
            """
        )

        # Insert rows
        cur.execute(
            "INSERT INTO stock_authorization (stock_type, authorized_shares, par_value) VALUES (?, ?, ?);",
            ("common", COMMON_AUTHORIZED_SHARES, COMMON_PAR_VALUE),
        )
        cur.execute(
            "INSERT INTO stock_authorization (stock_type, authorized_shares, par_value) VALUES (?, ?, ?);",
            ("preferred", PREFERRED_AUTHORIZED_SHARES, PREFERRED_PAR_VALUE),
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)

if __name__ == "__main__":
    main()
