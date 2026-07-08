import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic DB Generator for the Union Pacific share-repurchase scenario
# ---------------------------------------------------------------------------
# The question that the agent ultimately has to answer is:
# "What percent of the total number of shares purchased in the fourth quarter
#  of 2007 was attested to UPC by employees to pay stock-option exercise prices?"
#
# To be able to derive that percentage, two independent facts must be stored
# inside a database:
#   1. The total number of shares that were purchased during Q4-2007.
#   2. The number of shares that were delivered/attested by employees in the
#      same quarter (footnote [a] in the original disclosure).
#
# We therefore model the following minimal schema:
#   Table: share_repurchases_monthly
#       id                       INTEGER PRIMARY KEY AUTOINCREMENT
#       period                   TEXT                      -- e.g. "Oct 1-31 2007"
#       total_shares_purchased   INTEGER NOT NULL          -- raw share count
#       avg_price_paid           REAL                      -- average price (optional for the task)
#       shares_purchased_via_plan INTEGER                  -- if part of buy-back plan
#       max_shares_remaining     INTEGER                   -- remaining authorisation
#
#   Table: employee_attested_info
#       id                       INTEGER PRIMARY KEY AUTOINCREMENT
#       quarter                  TEXT UNIQUE NOT NULL      -- e.g. "Q4 2007"
#       employee_attested_shares INTEGER NOT NULL          -- 228 354
#
# Only the rows relevant for the question are inserted, but the schema leaves
# the door open for extra data in the augmented generator.
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table storing monthly repurchase data
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases_monthly (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period TEXT,
            total_shares_purchased INTEGER NOT NULL,
            avg_price_paid REAL,
            shares_purchased_via_plan INTEGER,
            max_shares_remaining INTEGER
        );
        """
    )

    # Table storing footnote data about employee-attested shares
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_attested_info (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter TEXT UNIQUE NOT NULL,
            employee_attested_shares INTEGER NOT NULL
        );
        """
    )

    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Monthly data drawn from the scenario table
    monthly_rows = [
        ("Oct 1 through Oct 31 2007",  99_782, 128.78, None, 9_774_279),
        ("Nov 1 through Nov 30 2007", 540_294, 124.70, 528_000, 9_246_279),
        ("Dec 1 through Dec 31 2007",1_986_078, 128.53,1_869_800, 7_376_479),
        # We also persist the quarter total for convenience
        ("Q4 2007 Total",           2_626_154, 127.75,2_397_800,       None)
    ]

    cur.executemany(
        """
        INSERT INTO share_repurchases_monthly (
            period, total_shares_purchased, avg_price_paid,
            shares_purchased_via_plan, max_shares_remaining
        ) VALUES (?, ?, ?, ?, ?);
        """,
        monthly_rows,
    )

    # Footnote [a] information – employee attested shares for Q4-2007
    cur.execute(
        """
        INSERT OR IGNORE INTO employee_attested_info (quarter, employee_attested_shares)
        VALUES (?, ?);
        """,
        ("Q4 2007", 228_354),
    )

    conn.commit()


def build_database(db_path: Path):
    # Remove existing DB to start fresh (idempotent generator)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for the Union Pacific share repurchase scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output path for the SQLite database file")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic finance database generated at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
