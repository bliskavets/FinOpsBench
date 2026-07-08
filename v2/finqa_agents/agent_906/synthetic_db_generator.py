import argparse
import sqlite3
import os

# Data derived from the markdown table inside the scenario description
MATURITIES_DATA = [
    ("2007", 130_206),
    ("2008", 33_117),
    ("2009", 372_725),
    ("2010", 265_915),
    ("2011", 273_761),
    ("thereafter", 1_261_265),
    ("total maturities", 2_336_989),
]

def build_database(path: str):
    # Remove existing file if present to start fresh
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Simple table holding year/label and corresponding amount in dollars
    cur.execute(
        """
        CREATE TABLE debt_maturities (
            label TEXT PRIMARY KEY,
            amount INTEGER NOT NULL
        )
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO debt_maturities (label, amount) VALUES (?, ?);",
        MATURITIES_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
