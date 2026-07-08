import argparse
import sqlite3


def create_production_table(conn: sqlite3.Connection):
    """Create the region_production table."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS region_production (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT UNIQUE NOT NULL,
            oil_mmbbls REAL NOT NULL,
            gas_bcf REAL NOT NULL,
            ngls_mmbbls REAL NOT NULL,
            total_mmboe REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_production_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows needed to answer the question."""
    data = [
        # region, oil_mmbbls, gas_bcf, ngls_mmbbls, total_mmboe
        ("u.s. onshore", 17, 736, 34, 174),
        ("canada", 28, 199, 3, 64),
        ("north america onshore", 45, 935, 37, 238),
    ]

    conn.executemany(
        """
        INSERT OR REPLACE INTO region_production (region, oil_mmbbls, gas_bcf, ngls_mmbbls, total_mmboe)
        VALUES (?, ?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for financial scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_production_table(conn)
        populate_production_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()