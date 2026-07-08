import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create the SQLite database with the minimal schema and data
    required to answer the downgrade-payment difference question.
    """
    # Remove existing DB if any (idempotent behaviour for reruns)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table capturing collateral / termination payments per notch downgrade
    cur.execute(
        """
        CREATE TABLE downgrade_payments (
            year INTEGER NOT NULL,
            notch_level INTEGER NOT NULL,  -- 1 = one-notch, 2 = two-notch
            payment_millions INTEGER NOT NULL,
            PRIMARY KEY (year, notch_level)
        );
        """
    )

    # Populate with just the data points needed (plus a bit extra context)
    data = [
        # year, notch_level, payment_millions
        (2012, 1, 1534),
        (2012, 2, 2500),
        (2013, 1, 911),
        (2013, 2, 2989),
    ]
    cur.executemany(
        "INSERT INTO downgrade_payments (year, notch_level, payment_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
