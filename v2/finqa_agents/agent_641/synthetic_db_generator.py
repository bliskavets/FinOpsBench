import argparse
import sqlite3

"""
This generator creates a minimal SQLite database that contains exactly the
information needed to compute the percentage of helium-related purchase
obligations over the total unconditional purchase obligations.

Database name (path) is provided via the --output argument (default
"synthetic_finance.db").

Schema:
1. purchase_obligations
   - year TEXT PRIMARY KEY  (e.g. '2017', '2018', ..., 'thereafter', 'total')
   - amount REAL            (numerical value, no $ sign)

2. helium_obligations
   - id INTEGER PRIMARY KEY AUTOINCREMENT
   - amount REAL            (numerical value of helium-related part)
   - note  TEXT             (free-form description)
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- create tables --- #
    cur.execute(
        """CREATE TABLE IF NOT EXISTS purchase_obligations (
                year   TEXT PRIMARY KEY,
                amount REAL NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS helium_obligations (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                note   TEXT
            );"""
    )

    # --- insert data --- #
    purchase_rows = [
        ("2017",      942.0),
        ("2018",      525.0),
        ("2019",      307.0),
        ("2020",      298.0),
        ("2021",      276.0),
        ("thereafter",2983.0),
        ("total",     5331.0),
    ]
    cur.executemany("INSERT OR IGNORE INTO purchase_obligations (year, amount) VALUES (?, ?);", purchase_rows)

    # helium specific obligation
    cur.execute(
        "INSERT INTO helium_obligations (amount, note) VALUES (?, ?);",
        (4000.0, "Approximate amount of purchase obligations related to helium.")
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database to generate")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()