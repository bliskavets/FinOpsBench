import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create SQLite database with capital lease obligations for 2010 and 2011.
    The amounts are stored in *thousands* of dollars, mirroring the source table.
    """
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow idempotent generation
    cur.execute("DROP TABLE IF EXISTS capital_lease_obligations")

    # Create table
    cur.execute(
        """
        CREATE TABLE capital_lease_obligations (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert synthetic data (taken from scenario table)
    obligations = [
        (2011, 19681),  # $19,681 thousand
        (2010, 28492),  # $28,492 thousand
    ]
    cur.executemany(
        "INSERT INTO capital_lease_obligations (year, amount_thousands) VALUES (?, ?)",
        obligations,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for capital lease obligations question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Filename for the SQLite DB")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()