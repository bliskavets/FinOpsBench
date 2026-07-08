import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create a SQLite database modeling unrealized losses related to derivative amounts.

    Schema:
        unrealized_loss_balances(
            contract_type TEXT,
            year INTEGER,
            balance INTEGER  -- stored in thousands, as in the scenario
        )
    The data include the two rows needed to answer the question as well as some
    additional distracting data (other years / contract types).
    """
    # If a file already exists, remove it to guarantee fresh deterministic build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE unrealized_loss_balances (
            contract_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            balance INTEGER NOT NULL
        )
        """
    )

    # Insert core rows needed for the answer
    core_rows = [
        ("interest rate swaps", 2009, 13053),
        ("interest rate swaps", 2008, 18874),
    ]

    # Insert some additional, irrelevant data to avoid trivial solutions
    distracting_rows = [
        ("interest rate swaps", 2010, 10500),
        ("currency swaps", 2009, 7000),
        ("currency swaps", 2008, 6500),
        ("equity forwards", 2009, 9000),
        ("equity forwards", 2008, 8800),
    ]

    cur.executemany(
        "INSERT INTO unrealized_loss_balances (contract_type, year, balance) VALUES (?, ?, ?)",
        core_rows + distracting_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()