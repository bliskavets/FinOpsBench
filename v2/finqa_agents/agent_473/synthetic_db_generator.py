import argparse
import sqlite3
from datetime import date, timedelta
import random

"""
synthetic_db_generator.py

This script builds the **minimal** synthetic sqlite database that contains all
information required to answer the following question:

    "The acquisition of Technoguide accounted for what percentage of shares
     outstanding?"

For the basic (non-augmented) environment we only keep the two data points
strictly necessary to compute the answer:

1.  How many shares were issued/outstanding because of the acquisition of
    Technoguide – 1,347,485.
2.  How many total shares were outstanding at the end of 2002 – 582,173,115.

The script therefore creates two tables:

    1. share_events         – every corporate action that affected shares
    2. year_end_outstanding – number of shares outstanding at year-end

Only the above two facts are inserted, but the schema is already expressive
enough for later extension in the augmented generator.
"""

# ---------------------------
# Helpers for random filler  |
# ---------------------------

EVENT_TYPES = [
    "employee_stock_purchase_plan",
    "director_grant",
    "option_exercise",
    "secondary_offering",
    "share_buyback",
]

def random_date(year: int) -> str:
    """Return a random ISO-formatted date within the given year."""
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    delta = (end - start).days
    return (start + timedelta(days=random.randint(0, delta))).isoformat()


def generate_filler_events(cur, year: int, n: int = 10):
    """Insert random, irrelevant share events so the table isn't trivial."""
    for _ in range(n):
        evt_type = random.choice(EVENT_TYPES)
        desc = evt_type.replace("_", " ").title()
        shares = random.randint(1_000, 2_000_000)  # random smallish amounts
        cur.execute(
            """
            INSERT INTO share_events (event_date, event_type, description, shares_outstanding_delta)
            VALUES (?,?,?,?)
            """,
            (
                random_date(year),
                evt_type,
                desc,
                shares,
            ),
        )

# ---------------------------
# Main generation logic      |
# ---------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Technoguide question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite database will be saved")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Drop tables if they already exist (makes the script re-entrant)
    cur.executescript(
        """
        DROP TABLE IF EXISTS share_events;
        DROP TABLE IF EXISTS year_end_outstanding;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE share_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date TEXT NOT NULL,
            event_type TEXT NOT NULL,
            description TEXT NOT NULL,
            shares_outstanding_delta INTEGER NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE year_end_outstanding (
            year INTEGER PRIMARY KEY,
            outstanding_shares INTEGER NOT NULL
        )
        """
    )

    # Insert the key fact – Technoguide acquisition
    cur.execute(
        """
        INSERT INTO share_events (event_date, event_type, description, shares_outstanding_delta)
        VALUES ( '2002-10-15', 'acquisition', 'Acquisition of Technoguide', 1347485 )
        """
    )

    # Insert the year-end outstanding shares for 2002 (needed denominator)
    cur.execute(
        """
        INSERT INTO year_end_outstanding (year, outstanding_shares)
        VALUES (2002, 582173115)
        """
    )

    # Add a handful of irrelevant random events to make the DB less trivial
    generate_filler_events(cur, year=2001, n=6)
    generate_filler_events(cur, year=2002, n=6)
    generate_filler_events(cur, year=2003, n=6)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()