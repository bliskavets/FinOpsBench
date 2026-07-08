import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Creates the SQLite database and populates it with synthetic data
    needed to answer the dividend-related question.

    Schema overview (minimal, just what is required for the baseline task):
        anticipated_dividends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            share_class TEXT NOT NULL,
            annual_dividend_millions REAL NOT NULL
        )

    Two rows are inserted, mirroring the scenario description:
        • Celanese – Series A Common Stock – 25 million
        • Celanese – Convertible Perpetual Preferred Stock – 10 million
    """

    # Delete existing DB to guarantee a clean build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1) Create table
    cursor.execute(
        """
        CREATE TABLE anticipated_dividends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            share_class TEXT NOT NULL,
            annual_dividend_millions REAL NOT NULL
        );
        """
    )

    # 2) Insert synthetic rows required for the task
    data = [
        ("Celanese", "Series A Common Stock", 25.0),  # the row the correct plan will rely on
        ("Celanese", "4.25% Convertible Perpetual Preferred Stock", 10.0),  # distractor / extra data
    ]

    cursor.executemany(
        """
        INSERT INTO anticipated_dividends (company_name, share_class, annual_dividend_millions)
        VALUES (?,?,?);
        """,
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for dividends question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
