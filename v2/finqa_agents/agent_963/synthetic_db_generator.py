import argparse
import sqlite3

# Raw table data from the scenario
RAW_ROWS = [
    ("2019", 124_176),
    ("2020", 159_979),
    ("2021", 195_848),
    ("2022", 267_587),
    ("2023", 3_945_053),
    ("2024 and thereafter", 475_000)
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS long_term_debt_maturity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO long_term_debt_maturity (year_label, amount_thousands) VALUES (?, ?)",
        RAW_ROWS,
    )
    conn.commit()


def build_database(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be saved")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()