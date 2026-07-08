import argparse
import sqlite3

# Hard-coded synthetic data mirroring the relevant fragment of the 10-K excerpt.
FINANCIAL_DATA = [
    # category, year, value (in millions USD)
    ("equity securities", 2015, 3781),
    ("equity securities", 2014, 4579),
    ("equity securities", 2013, 4974),

    ("debt securities and loans", 2015, 1655),
    ("debt securities and loans", 2014, 2246),
    ("debt securities and loans", 2013, 2044),

    ("total net revenues", 2015, 5436),
    ("total net revenues", 2014, 6825),
    ("total net revenues", 2013, 7018),

    ("operating expenses", 2015, 2402),
    ("operating expenses", 2014, 2819),
    ("operating expenses", 2013, 2686),

    ("pre-tax earnings", 2015, 3034),
    ("pre-tax earnings", 2014, 4006),
    ("pre-tax earnings", 2013, 4332),
]


def create_db(path: str):
    """Create a SQLite DB with a single table holding the financial metrics we need."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists – makes the script idempotent.
    cur.execute("DROP TABLE IF EXISTS financials")

    cur.execute(
        """
        CREATE TABLE financials(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO financials(category, year, value) VALUES(?,?,?)",
        FINANCIAL_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB required for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()