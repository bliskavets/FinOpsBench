import argparse
import os
import sqlite3


def create_synthetic_finance_db(db_path: str):
    """Create a SQLite database with synthetic data that is sufficient to answer
    the question: "What is the total value of granted shares of Everest Re during 2015, in millions?"

    The schema is intentionally minimal – only the information required to
    compute the answer (shares granted and their grant-date fair value) is
    stored, but we also add a few decoy rows/years to avoid the task being too
    trivial.
    """
    # If a DB already exists at the path, start from scratch so the script is
    # idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE performance_share_unit_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            status TEXT NOT NULL,          -- e.g. Granted, Vested, Forfeited
            shares INTEGER NOT NULL,
            fair_value_per_share REAL NOT NULL
        );
        """
    )

    # Insert synthetic rows.  Only the 2015-Granted row is actually necessary
    # for the target question, but extra rows make the environment noisier.
    rows = [
        # year, status, shares, fair_value_per_share (USD)
        (2014, "Granted",     15000, 160.00),
        (2014, "Vested",          0,   0.00),
        (2014, "Forfeited",       0,   0.00),

        (2015, "Granted",     10705, 178.84),  # <-- relevant row
        (2015, "Vested",          0,   0.00),
        (2015, "Forfeited",       0,   0.00),

        (2016, "Granted",     12000, 190.50),
        (2016, "Vested",          0,   0.00),
        (2016, "Forfeited",       0,   0.00),
    ]

    cur.executemany(
        """
        INSERT INTO performance_share_unit_awards (year, status, shares, fair_value_per_share)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)


if __name__ == "__main__":
    main()
