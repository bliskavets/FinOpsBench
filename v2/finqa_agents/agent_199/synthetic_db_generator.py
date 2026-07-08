import argparse
import os
import sqlite3

def create_database(db_path: str):
    """Creates a SQLite database modelling the contractual cash-obligation table
    that is referenced in the disclosure. Only the information necessary to
    answer the question (total obligations and the amount due in <1 year) is
    stored, but the schema leaves room for the other maturity buckets so that
    additional queries can exist later on.
    """

    # Delete existing file for idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create one table that mirrors the structure of the disclosure table
    cur.execute(
        """
        CREATE TABLE contractual_cash_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            total REAL NOT NULL,                  -- in millions of USD
            less_than_1_year REAL NOT NULL,       -- in millions of USD
            between_1_and_3_years REAL NOT NULL,
            between_4_and_5_years REAL NOT NULL,
            over_5_years REAL NOT NULL
        );
        """
    )

    # Insert the aggregate row that will actually be needed for the computation
    cur.execute(
        """
        INSERT INTO contractual_cash_obligations (
            category, total, less_than_1_year, between_1_and_3_years,
            between_4_and_5_years, over_5_years
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            "total contractual cash obligations",
            11394.0,  # total (in millions)
            2278.0,   # due < 1 year
            1694.0,
            2310.0,
            5112.0,
        ),
    )

    # Optional: insert a couple of individual obligation categories so the DB
    # does not look trivially small (these rows are *not* required for the
    # final answer, but may be useful for alternative reasoning paths).
    extra_rows = [
        ("long-term debt", 9276.0, 1973.0, 1169.0, 1944.0, 4190.0),
        ("operating leases", 1129.0, 237.0, 389.0, 228.0, 275.0),
        ("capital lease obligations", 989.0, 68.0, 136.0, 138.0, 647.0),
    ]
    cur.executemany(
        """
        INSERT INTO contractual_cash_obligations (
            category, total, less_than_1_year, between_1_and_3_years,
            between_4_and_5_years, over_5_years
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        extra_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path where the SQLite database should be written.")
    args = parser.parse_args()

    create_database(args.output)

    # The generator itself does not need to print anything; the presence of the
    # DB file is sufficient for downstream steps.


if __name__ == "__main__":
    main()
