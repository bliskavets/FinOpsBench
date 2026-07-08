import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta
from typing import List

# ----------------------------- Helper utilities ----------------------------- #

def random_partition(total: int, parts: int) -> List[int]:
    """Randomly split *total* (int) into *parts* positive integers that sum to *total*.
    We use a simple stick-breaking process and seed the RNG for determinism.
    """
    if parts <= 0:
        raise ValueError("parts must be a positive integer")
    if total <= 0:
        raise ValueError("total must be a positive integer")

    # Generate (parts-1) random cut points between 0 and total, sort them, then diff
    cut_points = sorted(random.sample(range(1, total), parts - 1))
    pieces = [a - b for a, b in zip(cut_points + [total], [0] + cut_points)]
    return pieces


# ----------------------------- Schema creation ------------------------------ #

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # High-level yearly summary
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_summary_yearly (
            year INTEGER PRIMARY KEY,
            total_shares INTEGER NOT NULL
        );
        """
    )

    # Monthly summary (one row per month)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_monthly_summary (
            year  INTEGER NOT NULL,
            month INTEGER NOT NULL,               -- 1-12
            total_shares INTEGER NOT NULL,
            PRIMARY KEY (year, month)
        );
        """
    )

    # Detailed individual transactions (one row per market trade)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id  INTEGER,
            trade_date  TEXT NOT NULL,           -- ISO8601 date
            shares      INTEGER NOT NULL,
            price       REAL NOT NULL,
            FOREIGN KEY (program_id) REFERENCES repurchase_programs(id)
        );
        """
    )

    # Repurchase programs authorised by the Board of Directors
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_programs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            program_name    TEXT NOT NULL,
            authorised_shares INTEGER,
            start_date      TEXT,
            end_date        TEXT
        );
        """
    )

    # Irrelevant but realistic distraction tables --------------------------- #

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_earnings (
            fiscal_year  INTEGER,
            fiscal_quarter INTEGER,
            earnings_per_share REAL,
            PRIMARY KEY (fiscal_year, fiscal_quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_stock_grants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            grant_date TEXT,
            shares INTEGER,
            vesting_date TEXT
        );
        """
    )

    conn.commit()


# ----------------------------- Data population ----------------------------- #

def populate_2014_repurchase_data(conn: sqlite3.Connection):
    """Populate the database with the detailed 2014 repurchase information.

    We insert:
    1. One repurchase program covering 2014-2017 (120M authorised shares).
    2. Synthetic daily/weekly transactions for each month of 2014 so that
       the totals align with the real figures given in the task description.
    """

    cur = conn.cursor()

    # Insert (or fetch if already exists) the repurchase program
    cur.execute(
        """
        INSERT INTO repurchase_programs (program_name, authorised_shares, start_date, end_date)
        VALUES ("2014-2017 Authorisation", 120000000, "2014-01-01", "2017-12-31");
        """
    )
    program_id = cur.lastrowid

    # ---- Hard numbers from the prompt ---- #
    yearly_total = 33_035_204  # Total shares repurchased during 2014
    q4_totals = {
        10: 3_087_549,  # October
        11: 1_877_330,  # November
        12: 2_787_108,  # December
    }

    # We create plausible (made-up) totals for Jan-Sep such that YTD matches 33,035,204
    jan_to_sep_totals = {
        1: 2_500_000,
        2: 2_800_000,
        3: 2_600_000,
        4: 3_000_000,
        5: 3_100_000,
        6: 3_200_000,
        7: 3_400_000,
        8: 2_300_000,
        9: 2_383_217,  # chosen to make the sum work out exactly
    }

    monthly_totals_2014 = {**jan_to_sep_totals, **q4_totals}

    # Sanity check
    assert sum(monthly_totals_2014.values()) == yearly_total, "Monthly totals do not add up to yearly total"

    random.seed(42)  # Determinism for reproducible DB

    # Insert monthly summary rows & detailed transactions
    for month, tot_shares in monthly_totals_2014.items():
        # -------------- monthly summary ------------------ #
        cur.execute(
            """
            INSERT INTO repurchase_monthly_summary (year, month, total_shares)
            VALUES (?, ?, ?)
            ON CONFLICT(year, month) DO UPDATE SET total_shares = excluded.total_shares;
            """,
            (2014, month, tot_shares),
        )

        # -------------- detailed transactions ------------- #
        # We'll create between 3 and 8 transactions per month
        n_trades = random.randint(3, 8)
        parts = random_partition(tot_shares, n_trades)

        # Start on the first day of the month and space trades 4-5 days apart
        trade_date = datetime(2014, month, 1)
        for shares in parts:
            price = round(random.uniform(95, 125), 2)  # arbitrary price range
            cur.execute(
                """
                INSERT INTO repurchase_transactions (program_id, trade_date, shares, price)
                VALUES (?, ?, ?, ?);
                """,
                (
                    program_id,
                    trade_date.strftime("%Y-%m-%d"),
                    shares,
                    price,
                ),
            )
            # advance trade_date by 4-7 days
            trade_date += timedelta(days=random.randint(4, 7))

    # ---- Yearly summary row ---- #
    cur.execute(
        """
        INSERT INTO repurchase_summary_yearly (year, total_shares)
        VALUES (?, ?)
        ON CONFLICT(year) DO UPDATE SET total_shares = excluded.total_shares;
        """,
        (2014, yearly_total),
    )

    conn.commit()


def populate_noise_data(conn: sqlite3.Connection):
    """Insert distracting data that is *not* required for the correct answer."""
    cur = conn.cursor()

    # Quarterly earnings for 2013-2015
    for yr in (2013, 2014, 2015):
        for q in (1, 2, 3, 4):
            eps = round(random.uniform(0.8, 2.5), 2)
            cur.execute(
                """
                INSERT INTO quarterly_earnings (fiscal_year, fiscal_quarter, earnings_per_share)
                VALUES (?, ?, ?)
                ON CONFLICT(fiscal_year, fiscal_quarter) DO NOTHING;
                """,
                (yr, q, eps),
            )

    # A handful of employee stock grants
    for _ in range(50):
        grant_date = datetime(2014, random.randint(1, 12), random.randint(1, 28))
        vest_date = grant_date.replace(year=grant_date.year + 3)
        cur.execute(
            """
            INSERT INTO employee_stock_grants (employee_id, grant_date, shares, vesting_date)
            VALUES (?, ?, ?, ?);
            """,
            (
                random.randint(1000, 9999),
                grant_date.strftime("%Y-%m-%d"),
                random.randint(50, 2_500),
                vest_date.strftime("%Y-%m-%d"),
            ),
        )

    conn.commit()


# ----------------------------- Main entry-point ----------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be stored",
    )
    args = parser.parse_args()

    # Remove old DB if it exists to remain idempotent
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_tables(conn)
        populate_2014_repurchase_data(conn)
        populate_noise_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
