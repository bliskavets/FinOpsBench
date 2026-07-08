import argparse
import sqlite3
import os
import random
from datetime import datetime, timedelta

###############################################################################
# Synthetic augmented database generator for the “mathematical range” task.   #
# This version purposefully introduces a richer schema and extra, irrelevant   #
# data intended to confuse naïve agents while preserving a clean multi-hop     #
# path to the correct answer.                                                  #
###############################################################################


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _remove_if_exists(path: str):
    """Delete the file at *path* if it already exists so we always build a
    fresh database from scratch."""
    if os.path.exists(path):
        os.remove(path)


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Create a *richer* schema compared with the minimal DB.

    NOTE – The earlier attempt had a NOT-NULL constraint on ``period_id`` in
    ``repurchase_summary`` but we subsequently insert an aggregated “total” row
    whose ``period_id`` is deliberately **NULL** (serves as bait for naïve
    agents).  Therefore we remove that NOT-NULL constraint so the insert will
    succeed.
    """

    # Master lookup table for reporting periods (one row per month).
    cur.execute(
        """
        CREATE TABLE reporting_periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            month       INTEGER NOT NULL,      -- 1-12
            month_name  TEXT    NOT NULL UNIQUE
        );
        """
    )

    # Repurchase summary table – the key data for the task.
    cur.execute(
        """
        CREATE TABLE repurchase_summary (
            id                       INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id                INTEGER,             -- NULL allowed for aggregated rows
            total_shares_purchased   INTEGER,
            avg_price_paid           REAL,
            shares_public_program    INTEGER,
            max_shares_remaining     INTEGER,
            FOREIGN KEY (period_id) REFERENCES reporting_periods(id)
        );
        """
    )

    # Noise: daily price history (not necessary for the correct plan).
    cur.execute(
        """
        CREATE TABLE daily_price_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id   INTEGER NOT NULL,
            trade_date  TEXT    NOT NULL,
            open        REAL,
            close       REAL,
            high        REAL,
            low         REAL,
            volume      INTEGER,
            FOREIGN KEY (period_id) REFERENCES reporting_periods(id)
        );
        """
    )

    # Completely unrelated table (additional distraction).
    cur.execute(
        """
        CREATE TABLE executive_compensation (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            exec_name   TEXT,
            year        INTEGER,
            cash_bonus  REAL,
            stock_award REAL
        );
        """
    )


# ---------------------------------------------------------------------------
# Data insertion helpers
# ---------------------------------------------------------------------------

def _insert_reporting_periods(cur: sqlite3.Cursor):
    """Populate ``reporting_periods`` with all months for the year 2012."""
    months = [
        (2012, 1, "january"),
        (2012, 2, "february"),
        (2012, 3, "march"),
        (2012, 4, "april"),
        (2012, 5, "may"),
        (2012, 6, "june"),
        (2012, 7, "july"),
        (2012, 8, "august"),
        (2012, 9, "september"),
        (2012, 10, "october"),   # relevant
        (2012, 11, "november"),  # relevant
        (2012, 12, "december"),  # relevant
    ]
    cur.executemany(
        "INSERT INTO reporting_periods (year, month, month_name) VALUES (?,?,?);",
        months,
    )


def _insert_repurchase_summaries(cur: sqlite3.Cursor):
    """Insert synthetic repurchase summary rows.

    Includes *irrelevant* months and one aggregated row (period_id NULL) that
    should be ignored by a proper solution.
    """

    summary_rows = [
        # Irrelevant months (noise)
        ("january", 100, 52.11, 80, 24000),
        ("february", 200, 57.23, 190, 23810),
        ("march", 300, 59.88, 295, 23515),
        # The three months that matter
        ("october", 13, 60.05, None, 22552),
        ("november", 750, 55.08, 750, 21802),
        ("december", 292, 55.74, 251, 21551),
    ]

    for month_name, total_shares, avg_price, shares_prog, max_remaining in summary_rows:
        cur.execute(
            """
            INSERT INTO repurchase_summary (
                period_id,
                total_shares_purchased,
                avg_price_paid,
                shares_public_program,
                max_shares_remaining
            )
            VALUES (
                (SELECT id FROM reporting_periods WHERE month_name = ?),
                ?,?,?,?
            );
            """,
            (month_name, total_shares, avg_price, shares_prog, max_remaining),
        )

    # Aggregated “total” row with NULL FK (bait)
    cur.execute(
        """
        INSERT INTO repurchase_summary (
            period_id, total_shares_purchased, avg_price_paid,
            shares_public_program, max_shares_remaining
        ) VALUES (NULL, 1055, 55.32, 1001, NULL);
        """
    )


def _insert_daily_prices(cur: sqlite3.Cursor):
    """Generate random daily prices for every period (pure distraction)."""
    cur.execute("SELECT id, month, year FROM reporting_periods;")
    periods = cur.fetchall()

    for pid, month, year in periods:
        start_date = datetime(year, month, 1)
        for i in range(10):  # 10 trading days per month (synthetic)
            trade_date = start_date + timedelta(days=i)
            open_p = round(random.uniform(50, 65), 2)
            close_p = round(open_p + random.uniform(-1.5, 1.5), 2)
            high_p = max(open_p, close_p) + round(random.uniform(0, 1.2), 2)
            low_p = min(open_p, close_p) - round(random.uniform(0, 1.2), 2)
            volume = random.randint(10_000, 200_000)
            cur.execute(
                """
                INSERT INTO daily_price_history (
                    period_id, trade_date, open, close, high, low, volume
                ) VALUES (?,?,?,?,?,?,?);
                """,
                (pid, trade_date.strftime("%Y-%m-%d"), open_p, close_p, high_p, low_p, volume),
            )


def _insert_exec_comp(cur: sqlite3.Cursor):
    """Insert irrelevant executive-compensation rows (another distraction)."""
    exec_rows = [
        ("Alice Smith", 2012, 1_200_000, 500_000),
        ("Bob Johnson", 2012, 950_000, 450_000),
        ("Carol Lee", 2012, 1_500_000, 800_000),
    ]
    cur.executemany(
        "INSERT INTO executive_compensation (exec_name, year, cash_bonus, stock_award) VALUES (?,?,?,?);",
        exec_rows,
    )


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Public API: build the augmented SQLite database at ``db_path``."""
    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_reporting_periods(cur)
    _insert_repurchase_summaries(cur)
    _insert_daily_prices(cur)
    _insert_exec_comp(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()