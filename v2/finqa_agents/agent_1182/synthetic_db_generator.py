import argparse
import os
import sqlite3

# Data extracted from the markdown table in the scenario
RAW_TABLE_DATA = {
    "balance beginning of the year": {2009: 75, 2008: 2},
    "additions for new sales": {2009: 33, 2008: 23},
    "change in estimate": {2009: 493, 2008: 59},
    "utilizations": {2009: -119, 2008: -9},
    "balance end of the year": {2009: 482, 2008: 75},
}

def create_db(path: str):
    # remove existing file to start fresh
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # One simple table that stores each metric-year combination
    cur.execute(
        """
        CREATE TABLE repurchase_reserve_activity (
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY(metric, year)
        )
        """
    )

    # Populate rows
    for metric, year_vals in RAW_TABLE_DATA.items():
        for yr, val in year_vals.items():
            cur.execute(
                "INSERT INTO repurchase_reserve_activity(metric, year, value) VALUES (?,?,?)",
                (metric.lower(), yr, val),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()