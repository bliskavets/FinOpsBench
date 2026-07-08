import argparse
import sqlite3


def create_debt_maturities_table(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year_label TEXT PRIMARY KEY,
            amount_millions INTEGER
        )
        """
    )
    conn.commit()


def populate_debt_maturities(conn):
    """Insert the synthetic data that mirrors the figures from the scenario table"""
    data = [
        ("2016", 976),
        ("2017", 2014),
        ("2018", 875),
        ("2019", 1100),
        ("2020", 414),
        ("thereafter", 9763),
        ("total", 13128),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO debt_maturities (year_label, amount_millions) VALUES (?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for Devon Energy debt maturities scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    try:
        create_debt_maturities_table(conn)
        populate_debt_maturities(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
