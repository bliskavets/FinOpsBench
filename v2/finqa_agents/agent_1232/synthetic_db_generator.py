import argparse
import os
import sqlite3


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database with catastrophe loss data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Remove any existing database at the same path so we always start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    # Create and populate the database
    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Core table necessary to answer the question
    cur.execute(
        """
        CREATE TABLE catastrophe_losses (
            calendar_year INTEGER PRIMARY KEY,
            pre_tax_loss  REAL            -- stored in millions of USD
        )
        """
    )

    # Insert the historical data exactly as it appears in the scenario
    rows = [
        (2010, 571.1),
        (2009, 67.4),
        (2008, 364.3),
        (2007, 160.0),
        (2006, 287.9),
    ]
    cur.executemany(
        "INSERT INTO catastrophe_losses (calendar_year, pre_tax_loss) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
