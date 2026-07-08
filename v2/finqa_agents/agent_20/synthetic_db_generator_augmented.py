import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
===================================
Creates a *richer* SQLite database than the base version.  The goal is to
obfuscate the path to the answer by splitting information across multiple
normalized tables, adding extra (irrelevant) years and divisions, and forcing
joins when the agent queries firm-wide daily P&L.

Schema
------
1. trading_days
   • date_id (PK)      – surrogate integer key
   • trading_date TEXT – ISO date string (YYYY-MM-DD)
   • year INTEGER

2. division_results
   • id (PK)           – autoincrement
   • date_id INTEGER   – FK → trading_days.date_id
   • division TEXT      – e.g. "IB", "CIO", "Mortgage"
   • gain_loss_mil REAL – P&L for that division on that day (USD millions)

Data logic for 2010 (the year that matters to the downstream question)
----------------------------------------------------------------------
• 261 total trading days (first 261 business days of 2010).
• Exactly 12 random days whose *sum across the three divisions* exceeds $210m.
• Exactly 13 random days with *negative* firm-wide P&L (≤ $-1m and ≥ $-150m).
• All remaining days have non-negative firm-wide P&L that does **not** exceed
  $210m.

For extra distraction, the generator also populates 2009 and 2011 with full
business-day calendars and random (irrelevant) data.
"""

###############################################################################
# Internal helpers
###############################################################################

WEEKENDS = {5, 6}  # Saturday (5) & Sunday (6)
DIVISIONS = ["IB", "CIO", "Mortgage"]


def _business_days_for_year(year: int, count: int | None = None) -> List[datetime]:
    """Return the first *count* business days for *year* (or the full year if
    *count* is None)."""
    current = datetime(year, 1, 1)
    days: List[datetime] = []
    while True:
        if current.weekday() not in WEEKENDS:
            days.append(current)
            if count and len(days) == count:
                break
        current += timedelta(days=1)
        # Safeguard – stop after 366 days to avoid infinite loop in leap years
        if current.year > year and not count:
            break
    return days


def _insert_trading_day(cur: sqlite3.Cursor, date_id: int, dt: datetime):
    cur.execute(
        "INSERT INTO trading_days (date_id, trading_date, year) VALUES (?,?,?)",
        (date_id, dt.date().isoformat(), dt.year),
    )


def _rand_split(total: float, parts: int) -> List[float]:
    """Split *total* into *parts* positive random numbers that sum to *total*.
    We use a simple stick-breaking method."""
    breaks = sorted([0.0, *[random.random() for _ in range(parts - 1)], 1.0])
    return [round((breaks[i + 1] - breaks[i]) * total, 2) for i in range(parts)]


def _populate_2010(cur: sqlite3.Cursor):
    TOTAL_DAYS = 261
    ABOVE_210 = 12
    LOSSES = 13

    days = _business_days_for_year(2010, TOTAL_DAYS)
    indices = list(range(TOTAL_DAYS))
    random.shuffle(indices)

    idx_above_210 = set(indices[:ABOVE_210])
    idx_losses = set(indices[ABOVE_210 : ABOVE_210 + LOSSES])

    for date_id, dt in enumerate(days, start=1):
        _insert_trading_day(cur, date_id, dt)

        if date_id - 1 in idx_above_210:
            firm_total = random.uniform(211, 400)
            splits = _rand_split(firm_total, len(DIVISIONS))
        elif date_id - 1 in idx_losses:
            firm_total = -random.uniform(1, 150)
            # Distribute losses unevenly; some divisions may even be positive
            # as long as the SUM equals firm_total.
            baseline = firm_total / len(DIVISIONS)
            splits = [baseline + random.uniform(-20, 20) for _ in DIVISIONS]
            adjustment = (firm_total - sum(splits)) / len(splits)
            splits = [round(x + adjustment, 2) for x in splits]
        else:
            firm_total = random.uniform(0, 210)
            splits = _rand_split(firm_total, len(DIVISIONS))

        # Insert per-division rows
        for division, pnl in zip(DIVISIONS, splits):
            cur.execute(
                "INSERT INTO division_results (date_id, division, gain_loss_mil) "
                "VALUES (?,?,?)",
                (date_id, division, pnl),
            )


def _populate_other_year(cur: sqlite3.Cursor, year: int):
    # Add noise data for distraction: roughly full business year (~252 days)
    days = _business_days_for_year(year)
    for offset, dt in enumerate(days, start=10000 * year):  # unique surrogate IDs
        date_id = offset + 1
        _insert_trading_day(cur, date_id, dt)
        # Random firm total between ‑200 and +350 (completely irrelevant)
        firm_total = random.uniform(-200, 350)
        splits = _rand_split(abs(firm_total), len(DIVISIONS))
        # Re-apply sign to splits if needed
        if firm_total < 0:
            splits = [-x for x in splits]
        for division, pnl in zip(DIVISIONS, splits):
            cur.execute(
                "INSERT INTO division_results (date_id, division, gain_loss_mil) "
                "VALUES (?,?,?)",
                (date_id, division, pnl),
            )


###############################################################################
# Public API
###############################################################################

def create_augmented_database(db_path: str):
    """Generate the augmented SQLite database at *db_path*."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop existing (to guarantee idempotency & fresh randomisation)
        cur.executescript(
            """
            DROP TABLE IF EXISTS division_results;
            DROP TABLE IF EXISTS trading_days;
            """
        )

        # Create fresh schema
        cur.executescript(
            """
            CREATE TABLE trading_days (
                date_id      INTEGER PRIMARY KEY,
                trading_date TEXT,
                year         INTEGER
            );

            CREATE TABLE division_results (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                date_id       INTEGER,
                division      TEXT,
                gain_loss_mil REAL,
                FOREIGN KEY (date_id) REFERENCES trading_days(date_id)
            );
            """
        )

        # Populate 2010 with carefully crafted distribution
        _populate_2010(cur)

        # Populate extra years for complexity / noise
        for noise_year in (2009, 2011):
            _populate_other_year(cur, noise_year)

        conn.commit()


###############################################################################
# CLI entry-point
###############################################################################


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database."
    )
    parser.add_argument("--output", dest="output", default=None, help="Alias for --db_path")
    parser.add_argument("--db_path", dest="db_path", default=None, help="Path to DB file")
    args = parser.parse_args()

    db_path = args.db_path or args.output or "synthetic_finance.db"
    create_augmented_database(db_path)


if __name__ == "__main__":
    main()
