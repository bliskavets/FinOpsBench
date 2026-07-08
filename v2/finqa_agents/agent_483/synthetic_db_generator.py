import argparse
import sqlite3
import os


def create_db(db_path: str):
    # If a database already exists at the path, remove it to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table that captures the impact on fair market value from a 10% change in interest rates
    cur.execute(
        """
        CREATE TABLE interest_rate_impact (
            year INTEGER PRIMARY KEY,
            increase_impact REAL, -- impact (in millions) from a 10% increase in rates
            decrease_impact REAL  -- impact (in millions) from a 10% decrease in rates
        );
        """
    )

    # Populate with the values extracted from the disclosure
    data = [
        (2018, -91.3, 82.5),  # year, increase impact, decrease impact
        (2017, -20.2, 20.6)
    ]
    cur.executemany(
        "INSERT INTO interest_rate_impact (year, increase_impact, decrease_impact) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main(output_path: str):
    create_db(output_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance database necessary to answer the market-risk question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()
    main(args.output)
