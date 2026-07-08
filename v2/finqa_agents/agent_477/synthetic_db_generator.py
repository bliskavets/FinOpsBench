import argparse
import sqlite3
import random
from pathlib import Path

"""
Synthetic DB Generator for the "share-repurchase" scenario

We create a very small SQLite database that contains exactly the
information required to compute
    1) the total number of shares repurchased during the whole year 2018
    2) the number of shares repurchased during the fourth quarter (Oct–Dec)

Schema
------
1. yearly_repurchases
   - year INTEGER PRIMARY KEY
   - total_shares INTEGER      -- total shares repurchased that year
   - avg_price   REAL          -- average price paid per share (not used now)

2. monthly_repurchases
   - year  INTEGER
   - month TEXT                -- e.g. "Jan", "Feb", ... , "Dec"
   - shares INTEGER            -- number of shares repurchased in the month
   - avg_price REAL            -- average price paid per share for the month

To make the environment look a bit more realistic we will populate all
12 months of 2018 with data.  For the nine months that are irrelevant
for the final answer we fill in random-looking numbers so that the Q4
figure cannot be derived without correctly summing Oct+Nov+Dec.
"""

# Deterministic random numbers for reproducibility
RNG = random.Random(42)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS yearly_repurchases;
        DROP TABLE IF EXISTS monthly_repurchases;

        CREATE TABLE yearly_repurchases (
            year INTEGER PRIMARY KEY,
            total_shares INTEGER NOT NULL,
            avg_price    REAL
        );

        CREATE TABLE monthly_repurchases (
            year  INTEGER NOT NULL,
            month TEXT    NOT NULL,
            shares INTEGER NOT NULL,
            avg_price REAL,
            PRIMARY KEY (year, month)
        );
        """
    )
    conn.commit()


def populate_2018_data(conn: sqlite3.Connection):
    """Insert realistic-looking 2018 share-repurchase data."""
    # Total for the entire year 2018 (taken from scenario)
    total_year_shares = 57_669_746
    avg_price_year = 143.70

    # Insert yearly summary
    conn.execute(
        """INSERT INTO yearly_repurchases(year, total_shares, avg_price)
               VALUES (?,?,?)""",
        (2018, total_year_shares, avg_price_year),
    )

    # Month-by-month data.  Real numbers for Q4, random for other months.
    real_q4_data = {
        "Oct": (6_091_605, 158.20),
        "Nov": (3_408_467, 147.91),
        "Dec": (3_007_951, 148.40),
    }

    months_order = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]

    for m in months_order:
        if m in real_q4_data:
            shares, price = real_q4_data[m]
        else:
            # Create plausible but irrelevant numbers so that Oct+Nov+Dec do
            # NOT trivially equal the yearly total.
            shares = RNG.randint(1_000_000, 7_000_000)
            price = round(RNG.uniform(120.0, 180.0), 2)
        conn.execute(
            """INSERT INTO monthly_repurchases(year, month, shares, avg_price)
                   VALUES (?,?,?,?)""",
            (2018, m, shares, price),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_2018_data(conn)
    finally:
        conn.close()

    print(f"Synthetic finance database generated at {args.output}")


if __name__ == "__main__":
    main()
