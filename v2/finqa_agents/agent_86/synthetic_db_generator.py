import argparse
import sqlite3

"""
This script generates a minimal synthetic finance-oriented SQLite database that
contains exactly the information required to answer the sample question:

    "In the equity plans for 2006, are there more shares issued than remaining
    in the plan?"

The table created is a *summary* of the company’s equity compensation plans for
one fiscal year (2006).  Additional complexity will be introduced in the
augmented version; for now we keep the schema focused and easy to reason about.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Remove any existing artefacts for repeatability
    cur.execute("DROP TABLE IF EXISTS equity_compensation_plan_summary;")

    cur.execute(
        """
        CREATE TABLE equity_compensation_plan_summary (
            year INTEGER NOT NULL,
            plan_category TEXT NOT NULL,            -- e.g., 'approved', 'not_approved', 'total'
            securities_to_be_issued INTEGER NOT NULL,  -- column (a) in the disclosure
            weighted_avg_exercise_price REAL,          -- column (b)
            securities_remaining_available INTEGER NOT NULL,  -- column (c)
            PRIMARY KEY (year, plan_category)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the numbers extracted from the provided disclosure for 2006."""
    cur = conn.cursor()
    rows = [
        # plan_category,          a,         b,      c
        (2006, "approved",        4_852_978, 26.69, 5_941_210),
        (2006, "not_approved",       2_013,  2013,      2_013),
        (2006, "total",           4_852_978, 26.69, 5_941_210),
    ]

    cur.executemany(
        """
        INSERT INTO equity_compensation_plan_summary
            (year, plan_category, securities_to_be_issued,
             weighted_avg_exercise_price, securities_remaining_available)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
