import argparse
import sqlite3
import os

# Data for the question.  Only the information needed to compute the answer is
# stored so that later tools can expose *just enough* to solve the task.
LEASE_PAYMENT_ROWS = [
    ("2007", 5320),
    ("2008", 5335),
    ("2009", 5075),
    ("2010", 4659),
    ("2011", 4712),
    ("2012 and thereafter", 12798),
    ("total", 37899),
]

def create_database(db_path: str):
    """Create a tiny SQLite DB containing annual future minimum lease payments."""

    # Remove an existing file so that repeated runs produce a fresh DB.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A single table is sufficient for the initial environment.
    cur.execute(
        """
        CREATE TABLE operating_lease_min_payments (
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL -- stored in thousands of USD
        );
        """
    )

    cur.executemany(
        "INSERT INTO operating_lease_min_payments (year_label, amount_thousands) VALUES (?, ?);",
        LEASE_PAYMENT_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the lease payments scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
