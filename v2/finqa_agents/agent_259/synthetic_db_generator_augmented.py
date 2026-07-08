import argparse
import os
import random
import sqlite3
import calendar
from datetime import date

# ---------------------------------------------------------------------------
# Helper functions for fake data generation (noise)
# ---------------------------------------------------------------------------

def _random_dollar(low: float = 50.0, high: float = 250.0) -> float:
    """Return a random dollar amount rounded to 2 decimals (used for noise rows)."""
    return round(random.uniform(low, high), 2)


def _add_months(src_date: date, months: int) -> date:
    """Safely add *months* months to *src_date*.

    When the destination month has fewer days than *src_date*, the day is
    clamped to the last valid day of the destination month to avoid
    ``ValueError: day is out of range for month``.
    """
    total_months = src_date.year * 12 + (src_date.month - 1) + months
    new_year, new_month = divmod(total_months, 12)
    new_month += 1  # divmod returns 0–11, whereas ``date`` expects 1–12
    last_day = calendar.monthrange(new_year, new_month)[1]
    new_day = min(src_date.day, last_day)
    return src_date.replace(year=new_year, month=new_month, day=new_day)


def _daterange(start: date, end: date, step_months: int = 3):
    """Yield dates from *start* to *end* (inclusive) every *step_months* months.

    This helper is robust to month-end corner-cases (e.g., 31st → 30th).
    """
    current = start
    while current <= end:
        yield current
        current = _add_months(current, step_months)


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create a more complex SQLite database with extra noise and split tables.

    The schema purposefully adds unrelated tables/rows so that answering the
    real question requires navigating multiple hops while ignoring distractors.
    """

    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE period (
            period_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL,
            period_label TEXT    NOT NULL UNIQUE,
            period_end   TEXT    NOT NULL                -- ISO date (YYYY-MM-DD)
        );

        CREATE TABLE period_metric (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id   INTEGER NOT NULL REFERENCES period(period_id),
            metric_name TEXT    NOT NULL,
            metric_val  REAL    NOT NULL
        );

        -- Completely unrelated to the question (decoy table)
        CREATE TABLE share_repurchase_program (
            program_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            announced_on TEXT NOT NULL,
            auth_amount  REAL NOT NULL                 -- billions USD
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the *essential* periods and metrics
    # ------------------------------------------------------------------
    target_rows = [
        # period_label, fiscal_year, period_end, effective_price
        ("fiscal 2012 december 2011", 2012, "2011-12-31", 101.75),
        ("fiscal 2012 july 2012",      2012, "2012-07-31", 125.50),
    ]

    for label, fy, end_date, price in target_rows:
        cur.execute(
            "INSERT INTO period (fiscal_year, period_label, period_end) VALUES (?, ?, ?)",
            (fy, label, end_date),
        )
        p_id = cur.lastrowid
        cur.execute(
            "INSERT INTO period_metric (period_id, metric_name, metric_val) VALUES (?, ?, ?)",
            (p_id, "effective_price_per_share", price),
        )

    # ------------------------------------------------------------------
    # Add *noise* periods and metrics
    # ------------------------------------------------------------------
    noise_start = date(2009, 3, 31)
    noise_end   = date(2014, 12, 31)

    target_labels_set = {row[0] for row in target_rows}

    for idx, period_end in enumerate(_daterange(noise_start, noise_end, step_months=3)):
        label = f"synthetic period {idx} {period_end.isoformat()}"
        # Avoid clobbering target rows
        if label in target_labels_set:
            continue
        fiscal_year = period_end.year if period_end.month > 9 else period_end.year - 1
        cur.execute(
            "INSERT INTO period (fiscal_year, period_label, period_end) VALUES (?, ?, ?)",
            (fiscal_year, label, period_end.isoformat()),
        )
        p_id = cur.lastrowid
        # Insert three random metrics per period (only one overlaps in name)
        for metric_name in ["effective_price_per_share", "deposits_under_plan", "reduction_in_shares"]:
            cur.execute(
                "INSERT INTO period_metric (period_id, metric_name, metric_val) VALUES (?, ?, ?)",
                (p_id, metric_name, _random_dollar()),
            )

    # ------------------------------------------------------------------
    # Populate the decoy share_repurchase_program table
    # ------------------------------------------------------------------
    programs = [
        ("2012-07-15", 1.5),
        ("2013-10-01", 5.0),
        ("2011-07-01", 2.0),
    ]
    cur.executemany(
        "INSERT INTO share_repurchase_program (announced_on, auth_amount) VALUES (?, ?)",
        programs,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance DB with noise & split tables.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
