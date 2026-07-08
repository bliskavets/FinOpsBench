import argparse
import sqlite3

"""
This script creates a tiny SQLite database that contains exactly the
information an agent needs to answer the question:

    "What is the total expected payments related to long-term debt,
     including capital leases in the next 24 months, in thousands?"

For the non-augmented version we keep the structure intentionally simple –
a single table `debt_maturities` with the scheduled cash payments (in
thousands) by calendar year label.  The agent will later add the figures
for year-labels 2008 and 2009 to obtain the correct answer 1 817 + 1 241 =
3 058.

Rows that are *not* required for the answer are also included so that the
database resembles the original note more faithfully and so that the same
schema can be reused when we build a more complex augmented version.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year_label TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection) -> None:
    rows = [
        ("2008", 1817),
        ("2009", 1241),
        ("2010", 78828),
        ("2011", 13714),
        ("2012", 1894998),
        ("thereafter", 2292895),
        ("total cash obligations", 4283493),
        ("accreted value of discount/premium", 1791),
        ("balance as of 2007-12-31", 4285284),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO debt_maturities (year_label, amount_thousands) VALUES (?, ?);",
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for debt maturities question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()
    main(args.output)
