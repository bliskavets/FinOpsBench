import argparse
import sqlite3

# Values taken from the scenario’s disclosure
PAYMENT_ROWS = [
    ("2016", 76676),
    ("2017", 75874),
    ("2018", 75849),
    ("2019", 50320),
    ("2020", 48000),
    ("thereafter", 64000),
    ("total minimum lease payments", 390719),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Only the information strictly necessary to answer the question is stored
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_lease_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            amount INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO capital_lease_payments (label, amount) VALUES (?, ?);",
        PAYMENT_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    # Create/connect to the DB
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
