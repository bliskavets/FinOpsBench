import argparse
import sqlite3

"""
Synthetic Database Generator for the financial-reporting scenario.
Creates the minimum schema required to answer the question:
"For unrealized losses related to derivative amounts included in accumulated
other comprehensive loss for the years ended December 31, what was the total
balance in accumulated other comprehensive loss for the two years combined?"

Schema
------
Table: derivative_unrealized_losses
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    contract_type   TEXT                -- e.g. "interest rate swaps"
    year            INTEGER             -- reporting year (2009, 2008, ...)
    balance_kusd    INTEGER             -- balance in *thousands* of USD

Only the two rows needed for 2009 and 2008 are inserted at this stage.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_unrealized_losses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            balance_kusd INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    data = [
        ("interest rate swaps", 2009, 13053),
        ("interest rate swaps", 2008, 18874),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO derivative_unrealized_losses (contract_type, year, balance_kusd)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the derivative losses scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite database will be stored.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()