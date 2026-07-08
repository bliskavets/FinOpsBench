import argparse
import sqlite3

# Data extracted from the scenario description.  Amounts are expressed in millions.
LEASE_DATA = [
    # (fiscal_period, operating_leases_mil, capital_leases_mil)
    ("fiscal 2020", 120.0, 0.2),
    ("fiscal 2021", 101.7, 0.1),
    ("fiscal 2022", 85.0, 0.0),
    ("fiscal 2023", 63.8, 0.0),
    ("fiscal 2024", 49.1, 0.0),
    ("after fiscal 2024", 63.0, 0.0),
    ("total noncancelable future lease commitments", 482.6, 0.3),
]

def create_db(path: str):
    """Create the SQLite database and populate it with lease commitment data."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists (idempotency when re-running the generator)
    cur.execute("DROP TABLE IF EXISTS lease_commitments")

    # Create table
    cur.execute(
        """
        CREATE TABLE lease_commitments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period TEXT NOT NULL,
            operating_leases_mil REAL NOT NULL,
            capital_leases_mil REAL NOT NULL
        )
        """
    )

    # Insert rows
    cur.executemany(
        """
        INSERT INTO lease_commitments (fiscal_period, operating_leases_mil, capital_leases_mil)
        VALUES (?, ?, ?)
        """,
        LEASE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic finance database created at {args.output}")


if __name__ == "__main__":
    main()