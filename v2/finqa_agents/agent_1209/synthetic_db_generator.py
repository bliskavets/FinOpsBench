import argparse
import sqlite3

# Values directly derived from the narrative ( amounts are already expressed in whole dollars )
RENTAL_SCHEDULE = [
    ("2007", 1_131_677),
    ("2008", 1_127_051),
    ("2009", 1_091_778),
    ("2010", 959_828),
    ("2011", 769_028),
    ("thereafter", 2_305_040),
    ("total", 7_384_402),
]

def build_database(db_path: str):
    """Create a tiny sqlite DB that contains the future minimum rental receipts schedule."""

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Drop if exists – makes the generator idempotent.
    cur.execute("DROP TABLE IF EXISTS future_rental_receipts")

    cur.execute(
        """
        CREATE TABLE future_rental_receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT NOT NULL,
            amount INTEGER NOT NULL  -- stored in thousands of USD, as in the filing
        )
        """
    )

    cur.executemany(
        "INSERT INTO future_rental_receipts (year_label, amount) VALUES (?, ?)", RENTAL_SCHEDULE
    )

    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db with rental schedule table.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()