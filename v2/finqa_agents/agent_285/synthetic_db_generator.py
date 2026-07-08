import argparse
import sqlite3


def create_db(db_path: str):
    """Creates a minimal SQLite database containing money pool receivable balances.
    The table is sufficient to answer the question about the combined balance for
    the period 2013–2016.
    """

    # Data sourced from the scenario table (amounts are in thousands)
    data = [
        (2013, 9223),
        (2014, 2373),
        (2015, 39926),
        (2016, 33809),
    ]

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Ensure idempotency if the generator is re-run
        cur.execute("DROP TABLE IF EXISTS money_pool_receivables")

        cur.execute(
            """
            CREATE TABLE money_pool_receivables (
                year INTEGER PRIMARY KEY,
                amount_thousands INTEGER NOT NULL
            )
            """
        )

        cur.executemany(
            "INSERT INTO money_pool_receivables (year, amount_thousands) VALUES (?, ?)",
            data,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()