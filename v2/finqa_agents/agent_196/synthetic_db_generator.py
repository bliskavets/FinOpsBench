import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator for the "Expected benefit payment" scenario.
# ---------------------------------------------------------------------------
# The database is purposely kept minimal for the initial (non-augmented) stage
# – only the data strictly required to compute the answer is inserted.
# ---------------------------------------------------------------------------
# Tables
#   benefit_payments
#       year TEXT          – calendar year label as it appears in the report
#       benefit_type TEXT  – "pension" | "other_postretirement"
#       amount INTEGER     – payment amount expressed in whole US$ millions
# ---------------------------------------------------------------------------
# By modelling data this way we can retrieve the separate numbers for 2007 and
# sum them in the tool layer or a user query.
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if exists for idempotency
    cur.execute("DROP TABLE IF EXISTS benefit_payments;")
    cur.execute(
        """
        CREATE TABLE benefit_payments (
            year TEXT NOT NULL,
            benefit_type TEXT NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (year, benefit_type)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        ("2005", "pension", 125),
        ("2005", "other_postretirement", 30),
        ("2006", "pension", 132),
        ("2006", "other_postretirement", 31),
        ("2007", "pension", 143),
        ("2007", "other_postretirement", 31),
        ("2008", "pension", 154),
        ("2008", "other_postretirement", 33),
        ("2009", "pension", 166),
        ("2009", "other_postretirement", 34),
        ("2010-2014", "pension", 1052),
        ("2010-2014", "other_postretirement", 193),
        ("total", "pension", 1772),
        ("total", "other_postretirement", 352),
    ]

    conn.executemany(
        "INSERT INTO benefit_payments (year, benefit_type, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()