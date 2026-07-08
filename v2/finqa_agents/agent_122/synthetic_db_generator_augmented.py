import argparse
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds an *augmented* version of the synthetic finance
SQLite database.  The schema is intentionally more granular and
contains additional, potentially-distracting data so that solving a
question about the total number of shares outstanding requires several
hops through the data (summing quarterly figures, etc.).

Schema
======
1. dividend_rates
   -----------------------------
   year      INTEGER
   quarter   INTEGER  (1 – 4)
   amount_per_share   REAL     -- USD per common share paid for the quarter

2. dividend_payments
   -----------------------------
   year      INTEGER
   quarter   INTEGER  (1 – 4)
   total_amount_millions REAL  -- Aggregate cash paid (USD millions)

3. corporate_actions (noise table)
   --------------------------------
   action_id   INTEGER PRIMARY KEY AUTOINCREMENT
   action_date TEXT     -- ISO date string
   action_type TEXT     -- e.g., "Merger", "Repurchase", etc.
   notes       TEXT

Only the dividend_* tables are relevant for answering the target
question, but extra rows/years and the corporate_actions table are
added to increase the search space.
"""

# ---------------------------------------------------------------------------
# Hard-coded deterministic dataset
# ---------------------------------------------------------------------------

DIVIDEND_RATES = [
    # year, quarter, per-share dividend
    # 2013 (distractor year)
    (2013, 1, 0.26), (2013, 2, 0.27), (2013, 3, 0.27), (2013, 4, 0.28),  # sum = 1.08
    # 2014 – **target year**
    (2014, 1, 0.27), (2014, 2, 0.27), (2014, 3, 0.28), (2014, 4, 0.28),  # sum = 1.10
    # 2015
    (2015, 1, 0.28), (2015, 2, 0.28), (2015, 3, 0.29), (2015, 4, 0.29),  # sum = 1.14
    # 2016
    (2016, 1, 0.29), (2016, 2, 0.29), (2016, 3, 0.29), (2016, 4, 0.29),  # sum = 1.16
    # 2017 (post-merger, distractor)
    (2017, 1, 0.30), (2017, 2, 0.30), (2017, 3, 0.30), (2017, 4, 0.30),
]

DIVIDEND_PAYMENTS = [
    # year, quarter, total cash paid (USD millions)
    # 2013 (distractor)
    (2013, 1, 40.5), (2013, 2, 41.0), (2013, 3, 41.5), (2013, 4, 42.0),  # sum ≈ 165.0
    # 2014 – **target** totals = 170.0
    (2014, 1, 42.0), (2014, 2, 42.0), (2014, 3, 43.0), (2014, 4, 43.0),
    # 2015 totals = 170.0 (same as 2014, distractor)
    (2015, 1, 42.0), (2015, 2, 42.0), (2015, 3, 43.0), (2015, 4, 43.0),
    # 2016 totals = 172.0
    (2016, 1, 43.0), (2016, 2, 43.0), (2016, 3, 43.0), (2016, 4, 43.0),
    # 2017 (distractor)
    (2017, 1, 44.0), (2017, 2, 44.0), (2017, 3, 44.0), (2017, 4, 44.0),
]

CORPORATE_ACTIONS = [
    (datetime(2015, 7, 2).isoformat(), "Merger Agreement", "Signed merger agreement with Aetna; dividend cap at $0.29."),
    (datetime(2015, 7, 3).isoformat(), "Share Repurchase Suspension", "Repurchase program suspended as announced 7/3/2015."),
    (datetime(2016, 10, 26).isoformat(), "Dividend Declaration", "Board declared $0.29 dividend subject to merger agreement cap."),
]

# ---------------------------------------------------------------------------
# DB generator implementation
# ---------------------------------------------------------------------------

def create_database(db_path: str = "synthetic_finance.db") -> None:
    """Create and populate the augmented SQLite database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they exist (idempotent generator)
    cur.executescript(
        """
        DROP TABLE IF EXISTS dividend_rates;
        DROP TABLE IF EXISTS dividend_payments;
        DROP TABLE IF EXISTS corporate_actions;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE dividend_rates (
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            amount_per_share REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_payments (
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            total_amount_millions REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE corporate_actions (
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_date TEXT NOT NULL,
            action_type TEXT NOT NULL,
            notes TEXT
        );
        """
    )

    # Insert data
    cur.executemany(
        "INSERT INTO dividend_rates (year, quarter, amount_per_share) VALUES (?, ?, ?);",
        DIVIDEND_RATES,
    )

    cur.executemany(
        "INSERT INTO dividend_payments (year, quarter, total_amount_millions) VALUES (?, ?, ?);",
        DIVIDEND_PAYMENTS,
    )

    cur.executemany(
        "INSERT INTO corporate_actions (action_date, action_type, notes) VALUES (?, ?, ?);",
        CORPORATE_ACTIONS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()