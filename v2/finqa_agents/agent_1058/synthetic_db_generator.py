import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that mirrors the contractual-obligations
schedule contained in the scenario description.  The schema is intentionally
kept very small – just enough to enable downstream tools to answer the
question "what percent of payments are deferred until after 2023?" by reading

    • the grand-total of contractual payments, and
    • the portion scheduled "thereafter" (i.e. beyond fiscal 2023).

Schema
======
obligations  (category TEXT PRIMARY KEY,
             total      REAL,
             fy2019     REAL,
             fy20_21    REAL,
             fy22_23    REAL,
             thereafter REAL)

Amounts are stored in "millions of USD" exactly as they appear in the table of
the disclosure.
"""

def create_schema(conn: sqlite3.Connection):
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            category TEXT PRIMARY KEY,
            total REAL,
            fy2019 REAL,
            fy20_21 REAL,
            fy22_23 REAL,
            thereafter REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Raw numbers extracted from the scenario table (already in millions USD).
    data = [
        (
            "long_term_debt_ex_capital_leases",
            6039.0,
            726.6,
            824.8,
            1351.0,
            3136.6,
        ),
        (
            "operating_lease_obligations",
            615.8,
            132.1,
            199.9,
            118.4,
            165.4,
        ),
        (
            "capital_lease_obligations",
            152.5,
            5.0,
            6.7,
            2.7,
            138.1,
        ),
        (
            "purchase_obligations_and_other",
            2210.5,
            1676.6,
            224.1,
            114.9,
            194.9,
        ),
        # The table itself contains a pre-calculated grand total line –
        # keep it so that tools may fetch it directly instead of re-summing.
        (
            "total",
            9017.8,
            2540.3,
            1255.5,
            1587.0,
            3635.0,
        ),
    ]

    cursor = conn.cursor()
    cursor.executemany(
        """
        INSERT OR REPLACE INTO obligations
            (category, total, fy2019, fy20_21, fy22_23, thereafter)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for contractual obligations scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(Path(args.output))
