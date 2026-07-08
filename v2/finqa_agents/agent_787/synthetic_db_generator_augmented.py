import argparse
import sqlite3
from pathlib import Path
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py

Creates a richer / noisier SQLite database than the minimal version used in
step-2.  The augmented schema intentionally introduces additional indirection
and potential distractors so that an agent must navigate several hops (e.g.,
quarter → period → repurchase record) to retrieve the information that
ultimately leads to the correct answer.

Schema (all tables use AUTOINCREMENT INTEGER PKs for simplicity):

1.  quarters
        id            INTEGER  PK
        year          INTEGER  NOT NULL
        quarter       INTEGER  NOT NULL   -- 1-4
        label         TEXT               -- e.g. "Q4-2016" (unique)

2.  periods
        id            INTEGER  PK
        quarter_id    INTEGER  NOT NULL  REFERENCES quarters(id)
        month_abbr    TEXT     NOT NULL  -- "Oct", "Nov", "Dec", etc.
        label         TEXT                -- full verbal label from disclosure

3.  share_repurchases
        id                   INTEGER PK
        period_id            INTEGER NOT NULL  REFERENCES periods(id)
        shares_purchased     INTEGER NOT NULL
        average_price        REAL
        shares_prog          INTEGER            -- part of program
        max_remaining        INTEGER            -- shares remaining in program

4.  stock_prices            -- a red-herring table
        trade_date           TEXT PRIMARY KEY   -- ISO date string
        close_price          REAL NOT NULL

The table `stock_prices` has no bearing on answering the question but exists to
make the DB appear realistic and to tempt the unwary model.

Besides inserting the 4Q-2016 data that is actually needed, we also insert a
complete set of 4Q-2015 rows plus several unrelated quarters.  This increases
noise without breaking the derivation path.
"""

# ---------------------------------------------------------------------------
# Helper data definitions
# ---------------------------------------------------------------------------

FOUR_Q_2016_ROWS = [
    # month_abbr,     label,                       shares,      avg_price, shares_prog, max_remaining
    ("Oct", "Oct. 1 through Oct. 31", 3_501_308,  92.89,      3_452_500, 23_769_426),
    ("Nov", "Nov. 1 through Nov. 30", 2_901_167,  95.68,      2_876_067, 20_893_359),
    ("Dec", "Dec. 1 through Dec. 31", 3_296_652, 104.30,      3_296_100, 17_597_259),
    ("Tot", "Total",                   9_699_127,  97.60,      9_624_667,        None),
]

# Fabricated but plausible data for 4Q-2015 (a distractor)
FOUR_Q_2015_ROWS = [
    ("Oct", "Oct. 1 through Oct. 31", 4_012_500,  88.10, 3_900_000, 30_000_000),
    ("Nov", "Nov. 1 through Nov. 30", 3_540_212,  90.75, 3_520_000, 26_460_000),
    ("Dec", "Dec. 1 through Dec. 31", 3_880_110,  93.00, 3_875_000, 22_580_000),
    ("Tot", "Total",                  11_432_822, 90.60, 11_295_000,       None),
]

OTHER_QUARTERS = [
    # (year, quarter) with dummy rows (only total row stored for brevity)
    (2016, 3, 8_200_000),
    (2017, 1, 7_950_000),
]

# ---------------------------------------------------------------------------
# Database construction
# ---------------------------------------------------------------------------

def create_schema(cur):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE quarters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            label TEXT UNIQUE
        );

        CREATE TABLE periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id INTEGER NOT NULL REFERENCES quarters(id),
            month_abbr TEXT NOT NULL,
            label TEXT
        );

        CREATE TABLE share_repurchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL REFERENCES periods(id),
            shares_purchased INTEGER NOT NULL,
            average_price REAL,
            shares_prog INTEGER,
            max_remaining INTEGER
        );

        CREATE TABLE stock_prices (
            trade_date TEXT PRIMARY KEY,
            close_price REAL NOT NULL
        );
        """
    )


def insert_quarter(cur, year: int, quarter: int):
    label = f"Q{quarter}-{year}"
    cur.execute(
        "INSERT INTO quarters (year, quarter, label) VALUES (?, ?, ?);",
        (year, quarter, label),
    )
    return cur.lastrowid


def insert_period(cur, quarter_id: int, month_abbr: str, label: str):
    cur.execute(
        "INSERT INTO periods (quarter_id, month_abbr, label) VALUES (?, ?, ?);",
        (quarter_id, month_abbr, label),
    )
    return cur.lastrowid


def insert_share_row(
    cur,
    period_id: int,
    shares: int,
    avg_price: float,
    shares_prog: int,
    max_remaining,
):
    cur.execute(
        """
        INSERT INTO share_repurchases (
            period_id, shares_purchased, average_price, shares_prog, max_remaining
        ) VALUES (?, ?, ?, ?, ?);
        """,
        (period_id, shares, avg_price, shares_prog, max_remaining),
    )


def populate_share_data(cur):
    # 4Q-2016
    q4_2016_id = insert_quarter(cur, 2016, 4)
    for month_abbr, label, shares, price, prog, max_rem in FOUR_Q_2016_ROWS:
        pid = insert_period(cur, q4_2016_id, month_abbr, label)
        insert_share_row(cur, pid, shares, price, prog, max_rem)

    # 4Q-2015 (distractor)
    q4_2015_id = insert_quarter(cur, 2015, 4)
    for month_abbr, label, shares, price, prog, max_rem in FOUR_Q_2015_ROWS:
        pid = insert_period(cur, q4_2015_id, month_abbr, label)
        insert_share_row(cur, pid, shares, price, prog, max_rem)

    # Other quarters with only total rows
    for year, qtr, total_shares in OTHER_QUARTERS:
        q_id = insert_quarter(cur, year, qtr)
        pid = insert_period(cur, q_id, "Tot", "Total")
        insert_share_row(cur, pid, total_shares, None, None, None)


def populate_stock_prices(cur):
    # Create a year of dummy daily prices for realism
    start_d = date(2016, 1, 1)
    for i in range(365):
        d = start_d + timedelta(days=i)
        # Simple sine-wave price movement, completely irrelevant data
        price = 80 + 10 * ((i % 30) / 30)
        cur.execute(
            "INSERT INTO stock_prices (trade_date, close_price) VALUES (?, ?);",
            (d.isoformat(), price),
        )


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        create_schema(cur)
        populate_share_data(cur)
        populate_stock_prices(cur)
        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    build_database(output_path)


if __name__ == "__main__":
    main()