import argparse
import sqlite3


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table to store the reconciliation of unrecognized tax benefits for 2007
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unrecognized_tax_benefits_2007 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        ("balance january 1 2007", 70),
        ("additions based on tax positions related to the current year", 12),
        ("additions for tax positions of prior years", 3),
        ("reductions for tax positions related to the current year", -23),
        ("settlements", -6),
        ("expiration of statute of limitations", -3),
        ("balance december 31 2007", 53),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO unrecognized_tax_benefits_2007 (item, amount_millions) VALUES (?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for unrecognized tax benefits question.")
    parser.add_argument("--output", type=str, default="synthetic_finance.db", help="Path to SQLite DB to create")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()