import argparse
import sqlite3

# Numeric values (in millions) reproduced from the scenario
DATA = [
    ("operating lease obligations", 835, 229),
    ("capital purchase obligations", 9029, 7888),
    ("other purchase obligations and commitments", 3249, 1272),
    ("tax obligations", 4732, 143),
    ("long-term debt obligations", 40187, 1518),
    ("other long-term liabilities", 1626, 722),
]

def create_db(path: str):
    """Create a SQLite database with a single table that stores the
    contractual-obligations figures required to solve the task.
    """
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop if exists for idempotency during local testing
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")

    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            payments_total INTEGER NOT NULL,          -- in millions
            payments_less_than_1_year INTEGER NOT NULL -- in millions
        )
        """
    )

    cur.executemany(
        """
        INSERT INTO contractual_obligations (category, payments_total, payments_less_than_1_year)
        VALUES (?, ?, ?)
        """,
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
