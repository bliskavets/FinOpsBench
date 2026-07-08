import argparse
import sqlite3
import os


def create_db(path: str):
    """Create a SQLite database file containing lease payment information
    relevant to the question. The schema is deliberately minimal for the
    initial environment – just enough to compute the required percentage.
    """
    # Remove existing file to allow repeatable runs
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Simple table that keeps operating & capital lease amounts in millions of dollars
    cur.execute(
        """
        CREATE TABLE lease_payments (
            label TEXT PRIMARY KEY,   -- year or descriptor (e.g., '2009', 'total_minimum_lease_payments')
            operating REAL,          -- operating lease amount
            capital   REAL           -- capital lease amount
        );
        """
    )

    # Data directly reflects the table from the scenario description
    rows = [
        ("2009", 657, 188),
        ("2010", 614, 168),
        ("2011", 580, 178),
        ("2012", 465, 122),
        ("2013", 389, 152),
        ("later years", 3204, 1090),
        ("total_minimum_lease_payments", 5909, 1898),
        ("amount_representing_interest", None, 628),
        ("present_value_minimum", None, 1270),
    ]

    cur.executemany("INSERT INTO lease_payments VALUES (?,?,?);", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic lease payment database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to create")
    args = parser.parse_args()

    create_db(args.output)
