import argparse
import sqlite3

"""
This script builds a very small SQLite database that contains exactly the
information required to answer the question:
    "what was the change in principal payments due in 2006 versus 2007 in thousands?"

The database will have a single table named `principal_repayments` with the
following columns:
    year TEXT      -- keeping it TEXT so we can store the literal "thereafter"
    amount INTEGER -- amount expressed in *thousands*

Only the rows appearing in the original disclosure are inserted.  The script
is intentionally minimal for the first (non-augmented) environment.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists so re-runs are idempotent
    cur.execute("DROP TABLE IF EXISTS principal_repayments")
    cur.execute(
        """
        CREATE TABLE principal_repayments (
            year TEXT PRIMARY KEY,
            amount INTEGER  -- amount in thousands
        )
        """
    )

    rows = [
        ("2004", 296184),
        ("2005", 357171),
        ("2006", 551539),
        ("2007", 807784),
        ("2008", 378841),
        ("thereafter", 1672866),
    ]

    cur.executemany("INSERT INTO principal_repayments (year, amount) VALUES (?, ?)", rows)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
