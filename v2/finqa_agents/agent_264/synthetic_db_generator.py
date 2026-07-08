import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal SQLite database containing the data necessary to
    compute the revenue percentage change between 2001 and 2002 for
    equity-method investments.
    """
    # Remove existing db if present to guarantee a fresh build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: equity_method_revenues
    # ------------------------------------------------------------------
    # year      : INTEGER (e.g., 2001)
    # revenue_million_usd : INTEGER (total revenue in USD millions)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE equity_method_revenues (
            year INTEGER PRIMARY KEY,
            revenue_million_usd INTEGER NOT NULL
        );
        """
    )

    # Insert the two years we care about plus an additional 2000 record to
    # emulate a realistic multi-year disclosure (not required for the
    # calculation but convenient for future extensions).
    rows = [
        (2000, 6241),  # USD millions
        (2001, 6147),
        (2002, 2832),
    ]
    cur.executemany("INSERT INTO equity_method_revenues VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for equity-method revenue question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database successfully created at {args.output}")