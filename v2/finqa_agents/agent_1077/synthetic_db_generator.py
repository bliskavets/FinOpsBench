import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal SQLite database that contains just enough data
(in *structured* form) to compute the answer for the current scenario:
    – The highest share price recorded for the quarter ended December 31 , 2007
    – The closing share price on February 29 , 2008

Two tables are created:
1. quarter_prices  – high / low prices for each reported quarter
2. closing_prices  – daily closing prices

Only the rows strictly required to answer the question are inserted, plus a
few neighbouring rows that appear in the original disclosure (this keeps the
schema realistic while still being compact).
"""

def build_db(db_path: Path):
    with sqlite3.connect(db_path) as conn:
        c = conn.cursor()

        # ------------------------------------------------------------------
        # 1. Quarterly high / low prices
        # ------------------------------------------------------------------
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS quarter_prices (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                year     INTEGER NOT NULL,
                quarter  TEXT    NOT NULL,  -- e.g. 'Q1', 'Q2', 'Q3', 'Q4'
                period_end TEXT  NOT NULL,  -- e.g. '2007-03-31'
                high     REAL    NOT NULL,
                low      REAL    NOT NULL
            );
            """
        )

        quarterly_rows = [
            # 2007
            (2007, 'Q1', '2007-03-31', 41.31, 36.63),
            (2007, 'Q2', '2007-06-30', 43.84, 37.64),
            (2007, 'Q3', '2007-09-30', 45.45, 36.34),
            (2007, 'Q4', '2007-12-31', 46.53, 40.08),
            # 2006  (not strictly needed but included for realism)
            (2006, 'Q1', '2006-03-31', 32.68, 26.66),
            (2006, 'Q2', '2006-06-30', 35.75, 27.35),
            (2006, 'Q3', '2006-09-30', 36.92, 29.98),
            (2006, 'Q4', '2006-12-31', 38.74, 35.21),
        ]
        c.executemany(
            """
            INSERT INTO quarter_prices (year, quarter, period_end, high, low)
            VALUES (?, ?, ?, ?, ?);
            """,
            quarterly_rows,
        )

        # ------------------------------------------------------------------
        # 2. Daily closing prices
        # ------------------------------------------------------------------
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS closing_prices (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_date  TEXT UNIQUE NOT NULL,  -- ISO format YYYY-MM-DD
                close       REAL NOT NULL
            );
            """
        )

        closing_rows = [
            # We only need one date, but add a couple of neighbours
            ('2008-02-28', 38.90),  # fabricated neighbouring value
            ('2008-02-29', 38.44),  # value mentioned in the scenario
            ('2008-03-03', 39.10),  # fabricated neighbouring value
        ]
        c.executemany(
            """
            INSERT INTO closing_prices (trade_date, close)
            VALUES (?, ?)
            ON CONFLICT(trade_date) DO NOTHING;
            """,
            closing_rows,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='synthetic_finance.db')
    args = parser.parse_args()

    db_path = Path(args.output)
    build_db(db_path)


if __name__ == '__main__':
    main()