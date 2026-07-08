import argparse
import sqlite3

# Data extracted from the scenario table
DATA = [
    ("2008", 317.0),
    ("2009", 275.0),
    ("2010", 236.0),
    ("2011", 214.0),
    ("2012", 191.0),
    ("later years", 597.0),
    ("total minimum payments required", 1830.0)
]

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (idempotency)
    cur.execute("DROP TABLE IF EXISTS OperatingLeasePayments")

    # Create the minimal table required for the task
    cur.execute(
        """
        CREATE TABLE OperatingLeasePayments (
            period TEXT PRIMARY KEY,
            amount_millions REAL
        )
        """
    )

    # Populate the table with the scenario data
    cur.executemany(
        "INSERT INTO OperatingLeasePayments (period, amount_millions) VALUES (?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()