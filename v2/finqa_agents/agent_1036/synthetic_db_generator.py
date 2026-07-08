import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB Generator (simple version)
# ---------------------------------------------------------------------------
# This generator builds the minimal database needed to answer the question:
#     “What was the federal-deposit-insurance-corporation-related expense as a
#      percent of the legal expense (for the most recent year presented)?”
#
# We model a single table called `expenses` with the following columns:
#     year      – INTEGER (e.g., 2015)
#     category  – TEXT    (e.g., "legal expense")
#     amount_mil – REAL   (expense amount in USD millions)
#
# NOTE: although the original report shows the values with symbols such as “$”,
#       we store the clean numeric figures (millions) for straightforward maths.
# ---------------------------------------------------------------------------

DATA_ROWS = [
    # year, category, amount (in millions)
    (2015, "legal expense", 2969),
    (2015, "fdic expense", 1227),
    (2014, "legal expense", 2883),
    (2014, "fdic expense", 1037),
    (2013, "legal expense", 11143),
    (2013, "fdic expense", 1496),
]

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop if exists (idempotency for repeated runs)
    cur.execute("DROP TABLE IF EXISTS expenses;")

    cur.execute(
        """
        CREATE TABLE expenses (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_mil REAL NOT NULL
        );
        """
    )

    cur.executemany(
        "INSERT INTO expenses (year, category, amount_mil) VALUES (?, ?, ?);",
        DATA_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
