import argparse
import sqlite3
import os

# Hard-coded data mirroring the scenario table
DATA = {
    "hum": {
        "2010-12-31": 100,
        "2011-12-31": 162,
        "2012-12-31": 128,
        "2013-12-31": 195,
        "2014-12-31": 274,
        "2015-12-31": 343,
    },
    "s&p 500": {
        "2010-12-31": 100,
        "2011-12-31": 102,
        "2012-12-31": 118,
        "2013-12-31": 157,
        "2014-12-31": 178,
        "2015-12-31": 181,
    },
    "peer group": {
        "2010-12-31": 100,
        "2011-12-31": 110,
        "2012-12-31": 129,
        "2013-12-31": 177,
        "2014-12-31": 226,
        "2015-12-31": 239,
    },
}


def create_schema(cursor):
    """Create tables necessary for the task."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_values (
            investment_name TEXT NOT NULL,
            date TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (investment_name, date)
        );
        """
    )


def populate_data(cursor):
    """Insert synthetic data into the DB based on the DATA constant."""
    for name, dated_vals in DATA.items():
        for date_str, val in dated_vals.items():
            cursor.execute(
                "INSERT INTO investment_values (investment_name, date, value) VALUES (?, ?, ?)",
                (name, date_str, val),
            )


def main(output_path: str):
    # If the DB already exists, recreate it from scratch for determinism.
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for stock-return scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    main(args.output)
