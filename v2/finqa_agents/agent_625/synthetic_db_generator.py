import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for the ABIOMED marketable-securities snippet.

The database contains one table, `securities`, that stores the amortised cost and
fair-market value for each class of investment security at a given balance-sheet
 date.

Schema (SQLite):
    CREATE TABLE securities (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        category        TEXT    NOT NULL,   -- e.g. 'available-for-sale'
        bs_date         TEXT    NOT NULL,   -- ISO date: YYYY-MM-DD (balance-sheet date)
        cost            INTEGER NOT NULL,   -- in US dollars (no cents)
        market_value    INTEGER NOT NULL    -- ditto
    );

The data are kept intentionally minimal — only what is needed to determine the
unrealised gain / loss for the available-for-sale portfolio on 31-Mar-2005 —
plus a handful of distractor rows so that reasoning over the `category` and the
`bs_date` is required.
"""

# ---------------------------------------------------------------------------
# Hard-coded synthetic rows
# ---------------------------------------------------------------------------

DATA = [
    #  Available-for-sale portfolio (relevant rows)  – figures taken from the
    #  scenario.  Cost approximates market value, therefore unrealised gain/loss = 0.
    ("available-for-sale", "2005-03-31", 4_218_000, 4_218_000),
    ("available-for-sale", "2006-03-31", 6_102_000, 6_102_000),

    #  Held-to-maturity portfolio (irrelevant to the question but present in
    #  the disclosure; serves as noise for the agent).
    ("held-to-maturity", "2005-03-31", 29_669_000, 29_570_000),
    ("held-to-maturity", "2006-03-31", 16_901_000, 16_866_000),

    #  Extra distraction: equity-method investments, different date.
    ("equity-method", "2004-03-31", 1_250_000, 1_400_000),
]


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def init_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS securities (
               id           INTEGER PRIMARY KEY AUTOINCREMENT,
               category     TEXT    NOT NULL,
               bs_date      TEXT    NOT NULL,
               cost         INTEGER NOT NULL,
               market_value INTEGER NOT NULL
           );"""
    )

    cur.executemany(
        "INSERT INTO securities (category, bs_date, cost, market_value) VALUES (?, ?, ?, ?);",
        DATA,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    with sqlite3.connect(db_path) as conn:
        init_db(conn)

    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
