import argparse, os, sqlite3

"""
This script generates a very small SQLite database that contains the
information necessary to compute the percentage share of 2017
commitments in the grand total of all contractual commitments that are
listed in the disclosure excerpt.

Table created
-------------
commitments_summary
    year            TEXT   -- "2015", "2016", "2017", "2018", "2019", "thereafter", "total"
    amount_millions REAL   -- numeric amount from the table (already in millions)
"""

def create_connection(db_path: str):
    # Remove an old database if it exists so the script is idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE commitments_summary (
            year TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        ("2015", 5497),
        ("2016", 1474),
        ("2017", 1196),
        ("2018", 899),
        ("2019", 641),
        ("thereafter", 3931),
        ("total", 13638),
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO commitments_summary(year, amount_millions) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    conn = create_connection(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
