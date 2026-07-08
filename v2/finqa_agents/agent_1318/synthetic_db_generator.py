import argparse
import sqlite3

# Data for synthetic database (amounts are expressed in thousands)
PAYMENT_DATA = {
    "2011": 257_971,
    "2012": 254_575,
    "2013": 251_268,
    "2014": 246_392,
    "2015": 238_035,
    "thereafter": 2_584_332,
    "total": 3_832_573,
}


def create_database(db_path: str):
    """Create an SQLite database and populate it with the future minimum rental payments table."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_payments (
            year_label TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert data
    cursor.executemany(
        "INSERT OR REPLACE INTO rental_payments (year_label, amount_thousands) VALUES (?, ?);",
        [(year, amt) for year, amt in PAYMENT_DATA.items()],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
