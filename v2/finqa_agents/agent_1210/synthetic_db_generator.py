import argparse
import sqlite3

# Data extracted from the scenario table (amounts in millions)
LEASE_DATA = [
    ("2008", 323.9, -40.9, 283.0),
    ("2009", 300.9, -37.5, 263.4),
    ("2010", 267.7, -31.0, 236.7),
    ("2011", 233.7, -25.7, 208.0),
    ("2012", 197.9, -20.2, 177.7),
    ("2013 and thereafter", 871.0, -33.1, 837.9),
    ("total", 2195.1, -188.4, 2006.7),
]

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (to allow re-generation)
    cur.execute("DROP TABLE IF EXISTS lease_commitments")

    # Create table schema for lease commitments
    cur.execute(
        """
        CREATE TABLE lease_commitments (
            period TEXT PRIMARY KEY,
            rent_obligations REAL NOT NULL,
            sublease_rental_income REAL NOT NULL,
            net_rent REAL NOT NULL
        )
        """
    )

    # Insert the synthetic rows
    cur.executemany(
        "INSERT INTO lease_commitments (period, rent_obligations, sublease_rental_income, net_rent) VALUES (?, ?, ?, ?)",
        LEASE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for lease commitments scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
