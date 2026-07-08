import argparse
import sqlite3
import os

# Synthetic database generator for the pension scenario.
# Only information strictly required for answering the current
# question is materialised – expected return amounts for 2007
# and 2008 (foreign plans).

def build_database(db_path: str):
    # Remove existing DB if any to guarantee idempotency when the
    # generator is executed multiple times during evaluation.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A minimal schema.  We keep it deliberately tiny at this stage –
    # the augmented generator will expand it later.
    cur.execute(
        """
        CREATE TABLE expected_returns (
            year INTEGER PRIMARY KEY,
            expected_return_million REAL -- dollar amounts in millions
        );
        """
    )

    # Insert the data points derived from the scenario narrative.
    data = [
        (2006, 384.0),
        (2007, 477.0),
        (2008, 487.0)
    ]
    cur.executemany(
        "INSERT INTO expected_returns (year, expected_return_million) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for the pension scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
