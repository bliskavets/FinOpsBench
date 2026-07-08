import argparse
import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path

"""
Synthetic DB generator – *fixed version*
---------------------------------------
The original script failed when the evaluation harness invoked it with the
command-line flag `--db_path`.  The harness expects **this** flag (sometimes it
uses `--output`).  To make the generator robust we now accept *both* aliases.

Schema created (unchanged):
    market_daily_results(
        trading_date   TEXT,   -- ISO date (YYYY-MM-DD)
        year           INTEGER,
        gain_loss_mil  REAL    -- daily market gain / loss in millions USD
    )

Data logic (faithful to scenario):
    • 261 total trading days for 2010
    • 12 days with gains > $210 m
    • 13 days with losses (none worse than –$210 m)
    • Remaining 236 days with modest gains (0–210 m)

Only 2010 is populated because that’s all we need for the downstream task.
"""

WEEKENDS = {5, 6}  # Saturday, Sunday indices returned by datetime.weekday()


def generate_trading_dates(year: int, total_days: int):
    """Generate the first `total_days` business-day dates for the given year."""
    current = datetime(year, 1, 1)
    dates = []
    while len(dates) < total_days:
        if current.weekday() not in WEEKENDS:
            dates.append(current.date())
        current += timedelta(days=1)
    return dates


def create_database(db_path: str):
    """Create the SQLite DB and populate synthetic market-daily results."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_daily_results (
            trading_date   TEXT,
            year           INTEGER,
            gain_loss_mil  REAL
        )
        """
    )

    TOTAL_DAYS = 261
    ABOVE_210 = 12
    LOSSES = 13

    dates_2010 = generate_trading_dates(2010, TOTAL_DAYS)

    indices = list(range(TOTAL_DAYS))
    random.shuffle(indices)

    idx_above_210 = set(indices[:ABOVE_210])
    idx_losses = set(indices[ABOVE_210:ABOVE_210 + LOSSES])

    for i, day in enumerate(dates_2010):
        if i in idx_above_210:
            gain = round(random.uniform(211, 400), 2)
        elif i in idx_losses:
            gain = round(random.uniform(-150, -1), 2)
        else:
            gain = round(random.uniform(0, 210), 2)

        cur.execute(
            "INSERT INTO market_daily_results (trading_date, year, gain_loss_mil) VALUES (?,?,?)",
            (day.isoformat(), 2010, gain),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for market-risk question.")
    parser.add_argument("--output", dest="output", default=None, help="(alias) Path to the SQLite DB file")
    parser.add_argument("--db_path", dest="db_path", default=None, help="Path to the SQLite DB file")
    args = parser.parse_args()

    db_path = args.db_path or args.output or "synthetic_finance.db"
    create_database(db_path)


if __name__ == "__main__":
    main()
