import sqlite3
import argparse
import os
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds an *augmented* SQLite database that models a richer slice of
corporate-finance information than the minimal version used in the basic
environment.  The additional complexity is meant to force multi-hop reasoning
for any agent that attempts to obtain the answer to the target question:

    "what was the percentage growth in the cash dividends from 2009 to 2010"

Key design choices for added difficulty:
1.  Cash-dividend information is now buried inside a `dividend_payments` table
    which may contain *multiple* payments per year and *multiple* payment types
    ("cash", "stock", "other").  Therefore, an agent must aggregate the cash
    payments for the relevant venture and fiscal year before performing the
    growth calculation.
2.  Several *irrelevant* ventures and payments are inserted to create noise so
    that naïve queries can easily be mis-led.

Schema (v2 – augmented):
    ventures
        venture_id      INTEGER  PRIMARY KEY
        name            TEXT     UNIQUE NOT NULL
        region          TEXT

    dividend_payments
        payment_id      INTEGER  PRIMARY KEY
        venture_id      INTEGER  NOT NULL         REFERENCES ventures(venture_id)
        year            INTEGER  NOT NULL
        payment_type    TEXT     NOT NULL         -- 'cash', 'stock', etc.
        amount_musd     REAL      NOT NULL        -- millions of USD

    exchange_rates      -- purely distracting data (never used for answer)
        year            INTEGER
        currency        TEXT
        usd_rate        REAL
        PRIMARY KEY (year, currency)

The database is stored at the path provided via --output (default:
`synthetic_finance.db`).  Any existing file with the same name will be deleted
so that repeated runs have deterministic output.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _remove_if_exists(path: Path):
    if path.exists():
        path.unlink()


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE ventures (
            venture_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            region       TEXT
        );

        CREATE TABLE dividend_payments (
            payment_id   INTEGER PRIMARY KEY,
            venture_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            payment_type TEXT    NOT NULL,
            amount_musd  REAL    NOT NULL,
            FOREIGN KEY (venture_id) REFERENCES ventures (venture_id)
        );

        -- Additional distractor table
        CREATE TABLE exchange_rates (
            year      INTEGER,
            currency  TEXT,
            usd_rate  REAL,
            PRIMARY KEY (year, currency)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def _populate_ventures(cur: sqlite3.Cursor):
    ventures = [
        (1, "China Acetate Ventures", "China"),
        (2, "Korea Engineering Plastics", "South Korea"),
        (3, "Fortron Industries", "USA"),
        (4, "Polyplastics", "Japan"),  # noise only
    ]
    cur.executemany("INSERT INTO ventures (venture_id, name, region) VALUES (?, ?, ?);", ventures)


def _populate_dividend_payments(cur: sqlite3.Cursor):
    """Insert multiple payment rows per year / venture / type to force aggregation."""
    payments = []

    # Helper to extend list quickly
    def add(pid_start: int, venture_id: int, year: int, payment_type: str, splits: list[float]):
        nonlocal payments
        for idx, amt in enumerate(splits, start=0):
            payments.append((pid_start + idx, venture_id, year, payment_type, amt))
        return pid_start + len(splits)

    pid = 1
    # ----------------------------------------------------
    # Venture 1 – China Acetate Ventures  (relevant!)
    # ----------------------------------------------------
    for yr, total in [(2009, 56.0), (2010, 71.0), (2011, 78.0)]:
        # split each cash dividend into *two* payments to require aggregation
        half1 = round(total * 0.55, 2)
        half2 = round(total - half1, 2)
        pid = add(pid, 1, yr, "cash", [half1, half2])
        # add one stock dividend just for distraction
        pid = add(pid, 1, yr, "stock", [round(total * 0.1, 2)])

    # ----------------------------------------------------
    # Venture 2 – Korea Engineering Plastics (noise)
    # ----------------------------------------------------
    noise_data = {
        2: {2009: 25.0, 2010: 32.0, 2011: 45.0},
        3: {2009: 15.0, 2010: 18.0, 2011: 26.0},
        4: {2009: 12.0, 2010: 14.0, 2011: 16.0},
    }
    for venture_id, year_map in noise_data.items():
        for yr, total in year_map.items():
            # random split pattern: 65/35
            split1 = round(total * 0.65, 2)
            split2 = round(total - split1, 2)
            pid = add(pid, venture_id, yr, "cash", [split1, split2])
            # occasional non-cash payments
            if yr % 2 == 0:
                pid = add(pid, venture_id, yr, "other", [round(total * 0.05, 2)])

    # Bulk insert
    cur.executemany(
        "INSERT INTO dividend_payments (payment_id, venture_id, year, payment_type, amount_musd) "
        "VALUES (?, ?, ?, ?, ?);",
        payments,
    )


def _populate_exchange_rates(cur: sqlite3.Cursor):
    rows = []
    for year in range(2008, 2013):
        for ccy, rate in [("EUR", 1.35), ("JPY", 0.0091), ("CNY", 0.15)]:
            rows.append((year, ccy, rate))
    cur.executemany("INSERT INTO exchange_rates (year, currency, usd_rate) VALUES (?, ?, ?);", rows)


# ---------------------------------------------------------------------------
# Public entry-point
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str | os.PathLike):
    path = Path(db_path)
    _remove_if_exists(path)

    conn = sqlite3.connect(path.as_posix())
    _create_schema(conn)
    cur = conn.cursor()

    _populate_ventures(cur)
    _populate_dividend_payments(cur)
    _populate_exchange_rates(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for the finance environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
