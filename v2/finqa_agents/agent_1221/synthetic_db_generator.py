import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator (step 2 – simple version)
# ---------------------------------------------------------------------------
# The database models the share-repurchase disclosure that appeared in the
# scenario.  We only create the information that is strictly required to
# answer the question «what portion of total shares repurchased in the fourth
# quarter of 2010 occurred during October?».  Therefore, we only need the
# number of shares repurchased for (i) October 2010 and (ii) the whole fourth
# quarter of 2010.
#
# For future extensibility we nevertheless store *all* rows that were visible
# in the disclosure in a single table called `repurchase_stats` with the
# following schema:
#     id                       INTEGER PRIMARY KEY
#     period                   TEXT            -- e.g. "october 2010"
#     period_type              TEXT            -- "monthly" or "quarterly"
#     shares_purchased         INTEGER         -- numeric value only (no commas)
#     average_price            REAL            -- price per share (optional)
#     plan_shares              INTEGER         -- same as shares_purchased in
#                                                 this scenario, kept for
#                                                 completeness
#     remaining_authority_mil  REAL            -- $ millions that remain under
#                                                 the buy-back programme
#
# The generator can be invoked with
#     python synthetic_db_generator.py --output synthetic_finance.db
# ---------------------------------------------------------------------------

def populate_db(conn: sqlite3.Connection):
    """Insert the hard-coded rows reflecting the scenario."""
    rows = [
        # period, period_type, shares_purchased, average_price, plan_shares, remaining_authority_mil
        ("october 2010",        "monthly",   722_890, 50.76, 722_890, 369.1),
        ("november 2010",       "monthly",   400_692, 51.81, 400_692, 348.3),
        ("december 2010",       "monthly",   337_100, 50.89, 337_100, 331.1),
        ("total fourth quarter","quarterly",1_460_682,51.08,1_460_682, 331.1),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO repurchase_stats (
            period,
            period_type,
            shares_purchased,
            average_price,
            plan_shares,
            remaining_authority_mil
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    """Create the database schema (single table for this step)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_stats (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            period                  TEXT NOT NULL,
            period_type             TEXT NOT NULL,
            shares_purchased        INTEGER NOT NULL,
            average_price           REAL,
            plan_shares             INTEGER,
            remaining_authority_mil REAL
        )
        """
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database that will be generated",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()