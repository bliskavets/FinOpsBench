import argparse
import sqlite3
import random
from pathlib import Path
from datetime import date, timedelta

"""
Augmented Synthetic DB Generator for the share-repurchase scenario

Compared with the minimal DB, the augmented version introduces more
real-looking structure and noise so that solving the task requires a
longer reasoning chain.

Schema (SQLite)
----------------
1. companies
   id INTEGER PRIMARY KEY
   name TEXT

2. buyback_programs
   id INTEGER PRIMARY KEY
   company_id INTEGER REFERENCES companies(id)
   program_name TEXT
   start_date TEXT  -- ISO date
   end_date   TEXT
   authorized_shares INTEGER

3. repurchase_batches
   id INTEGER PRIMARY KEY
   program_id INTEGER REFERENCES buyback_programs(id)
   batch_date TEXT      -- ISO date (YYYY-MM-DD)
   shares INTEGER       -- shares bought in this batch
   price_per_share REAL

   *Multiple batches occur within a month.*  To know how many shares were
   bought in a month or a quarter one has to aggregate rows.

4. financial_summary
   company_id INTEGER
   year INTEGER
   metric_name TEXT    -- e.g. "total_shares_repurchased"
   metric_value REAL   -- stored as REAL to keep generality
   PRIMARY KEY (company_id, year, metric_name)

Only a subset of the tables/rows is ultimately required to answer the
question, but extra noise is generated to make the environment harder.
"""

RNG = random.Random(12345)  # deterministic

COMPANY_ID = 1
PROGRAM_ID = 1

# The real numbers from the scenario
TOTAL_YEAR_SHARES = 57_669_746
Q4_MONTHLY = {
    "Oct": 6_091_605,
    "Nov": 3_408_467,
    "Dec": 3_007_951,
}
MONTHS_ORDER = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
    "Oct", "Nov", "Dec"
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS financial_summary;
        DROP TABLE IF EXISTS repurchase_batches;
        DROP TABLE IF EXISTS buyback_programs;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE buyback_programs (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            program_name TEXT,
            start_date TEXT,
            end_date   TEXT,
            authorized_shares INTEGER,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE repurchase_batches (
            id INTEGER PRIMARY KEY,
            program_id INTEGER NOT NULL,
            batch_date TEXT NOT NULL,
            shares INTEGER NOT NULL,
            price_per_share REAL,
            FOREIGN KEY(program_id) REFERENCES buyback_programs(id)
        );

        CREATE TABLE financial_summary (
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            PRIMARY KEY (company_id, year, metric_name)
        );
        """
    )
    conn.commit()


def daterange(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


def insert_static_data(conn: sqlite3.Connection):
    # company
    conn.execute("INSERT INTO companies(id, name) VALUES (?,?)", (COMPANY_ID, "UPC Corp"))

    # single program covering 2017-2020
    conn.execute(
        """INSERT INTO buyback_programs(id, company_id, program_name, start_date, end_date, authorized_shares)
               VALUES (?,?,?,?,?,?)""",
        (
            PROGRAM_ID,
            COMPANY_ID,
            "Share Repurchase Program 2017-2020",
            "2017-01-01",
            "2020-12-31",
            120_000_000,
        ),
    )
    conn.commit()


def populate_2018_batches(conn: sqlite3.Connection):
    """Generate repurchase_batches for each month in 2018.

    For each month we create 1-4 batches with shares summing to the month
    total.  For Jan-Sep we generate random totals such that the grand sum
    across the whole year matches TOTAL_YEAR_SHARES.
    """

    # Determine totals for Jan-Sep so that overall year matches
    remaining_shares = TOTAL_YEAR_SHARES - sum(Q4_MONTHLY.values())

    # random positive integers for 9 months that sum to remaining_shares
    random_weights = [RNG.random() for _ in range(9)]
    total_weights = sum(random_weights)
    jan_sep_totals = [int(remaining_shares * w / total_weights) for w in random_weights]

    # Adjust rounding error on last month
    correction = remaining_shares - sum(jan_sep_totals)
    jan_sep_totals[-1] += correction

    monthly_totals = {}
    for i, m in enumerate(MONTHS_ORDER):
        if m in Q4_MONTHLY:
            monthly_totals[m] = Q4_MONTHLY[m]
        else:
            monthly_totals[m] = jan_sep_totals[i]

    # Insert batches
    batch_id = 1
    for idx, mon in enumerate(MONTHS_ORDER):
        total_for_month = monthly_totals[mon]
        # choose how many batches this month
        batches = RNG.randint(1, 4)
        # create random split
        weights = [RNG.random() for _ in range(batches)]
        weight_sum = sum(weights)
        shares_split = [int(total_for_month * w / weight_sum) for w in weights]
        shares_split[-1] += total_for_month - sum(shares_split)  # fix rounding

        # Determine price per share around realistic range 120-180
        for j in range(batches):
            day = RNG.randint(1, 28)  # keep valid for all months
            batch_date = date(2018, idx + 1, day).isoformat()
            price = round(RNG.uniform(120.0, 180.0), 2)
            conn.execute(
                """INSERT INTO repurchase_batches(id, program_id, batch_date, shares, price_per_share)
                       VALUES (?,?,?,?,?)""",
                (batch_id, PROGRAM_ID, batch_date, shares_split[j], price),
            )
            batch_id += 1

    conn.commit()


def insert_financial_summary(conn: sqlite3.Connection):
    # Store the yearly total in a generic summary table
    conn.execute(
        """INSERT INTO financial_summary(company_id, year, metric_name, metric_value)
               VALUES (?,?,?,?)""",
        (COMPANY_ID, 2018, "total_shares_repurchased", float(TOTAL_YEAR_SHARES)),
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

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    # (Over)write the file
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_static_data(conn)
        populate_2018_batches(conn)
        insert_financial_summary(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic finance database generated at {args.output}")


if __name__ == "__main__":
    main()
