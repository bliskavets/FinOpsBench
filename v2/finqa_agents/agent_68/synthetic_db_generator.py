import argparse
import sqlite3
import os

def create_synthetic_finance_db(db_path: str):
    """Create a tiny synthetic sqlite database containing only the data
    required to answer the question about the change in carrying amount
    from 2007 to 2008.
    """
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1 table holding the carrying amount (in millions) per year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS carrying_amounts (
            year INTEGER PRIMARY KEY,
            amount_millions INTEGER
        );
        """
    )

    # Populate with the two rows relevant for the question
    rows = [
        (2007, 6392),  # December 31, 2007 carrying amount (in millions)
        (2008, 4273),  # December 31, 2008 carrying amount (in millions)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO carrying_amounts (year, amount_millions) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance sqlite database needed for the environment."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be saved.",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)


if __name__ == "__main__":
    main()
