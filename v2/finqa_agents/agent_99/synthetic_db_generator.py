import argparse
import sqlite3
from pathlib import Path

# Raw data extracted from scenario table for populating the DB
COMPANIES = [
    ("delphi automotive plc",),
    ("s&p 500",),
    ("automotive supplier peer group",),
]

# Map company name to the list of (date, value)
# Dates are normalised to ISO format so they can be ordered / queried easily.
STOCK_PRICES = {
    "delphi automotive plc": [
        ("2011-11-17", 100.00),
        ("2011-12-31", 100.98),
        ("2012-12-31", 179.33),
        ("2013-12-31", 285.81),
        ("2014-12-31", 350.82),
        ("2015-12-31", 418.67),
    ],
    "s&p 500": [
        ("2011-11-17", 100.00),
        ("2011-12-31", 100.80),
        ("2012-12-31", 116.93),
        ("2013-12-31", 154.80),
        ("2014-12-31", 175.99),
        ("2015-12-31", 178.43),
    ],
    "automotive supplier peer group": [
        ("2011-11-17", 100.00),
        ("2011-12-31", 89.62),
        ("2012-12-31", 109.96),
        ("2013-12-31", 166.26),
        ("2014-12-31", 176.25),
        ("2015-12-31", 171.91),
    ],
}

def create_database(db_path: Path):
    # Remove existing DB to start fresh (helps during dev/tests)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            price_date TEXT NOT NULL,   -- ISO date string YYYY-MM-DD
            price_value REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # Insert companies
    cur.executemany("INSERT INTO companies(name) VALUES(?)", COMPANIES)

    # Insert stock prices
    for company_name, price_points in STOCK_PRICES.items():
        cur.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
        company_id = cur.fetchone()[0]
        rows_to_insert = [(company_id, date, val) for date, val in price_points]
        cur.executemany(
            "INSERT INTO stock_prices (company_id, price_date, price_value) VALUES (?,?,?)",
            rows_to_insert,
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite DB file that will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)

    print(f"Synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
