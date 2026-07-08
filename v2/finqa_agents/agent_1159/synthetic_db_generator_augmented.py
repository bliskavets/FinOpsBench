import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator for the performance-graph scenario.

Goals of the augmentation
=========================
1.  Split the previously single table into multiple related tables so an agent
    must perform at least one JOIN (or use multiple helper tools) to collect
    the information.
2.  Add irrelevant / distractor data that look plausible but are not required
    for the target query.
3.  Store the baseline investment amount in its own table instead of hard-
    coding the *100* figure.

Schema overview
===============
companies
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL
    sector      TEXT        NULL            -- purely distractor metadata

baselines
    id          INTEGER PRIMARY KEY CHECK (id = 1) -- single-row table
    description TEXT
    amount      REAL NOT NULL                -- e.g. 100.0

cumulative_returns
    company_id  INTEGER NOT NULL            -- FK → companies.id
    year        INTEGER NOT NULL
    return      REAL    NOT NULL
    PRIMARY KEY (company_id, year)

special_events      -- totally irrelevant to the task (noise)
    id          INTEGER PRIMARY KEY
    company_id  INTEGER NOT NULL            -- FK → companies.id
    event_date  TEXT    NOT NULL            -- ISO date
    description TEXT    NOT NULL

The answer we ultimately care about is still the 2013 cumulative total return
for Edwards Lifesciences (239.34) vs. the baseline investment amount (100.0).
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            id      INTEGER PRIMARY KEY,
            name    TEXT    UNIQUE NOT NULL,
            sector  TEXT
        );

        CREATE TABLE IF NOT EXISTS baselines (
            id          INTEGER PRIMARY KEY CHECK (id = 1),
            description TEXT,
            amount      REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cumulative_returns (
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            return      REAL    NOT NULL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );

        -- Completely irrelevant — just noise.
        CREATE TABLE IF NOT EXISTS special_events (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            event_date  TEXT    NOT NULL,
            description TEXT    NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Companies -----------------------------------------------------------
    companies = [
        (1, "Edwards Lifesciences", "Health Care Equipment"),
        (2, "S&P 500", "Index"),
        (3, "S&P 500 Healthcare Equipment Index", "Index"),
        # A few extra distractor companies
        (4, "Acme Corp", "Industrials"),
        (5, "Globex Corporation", "Consumer Discretionary"),
    ]
    cur.executemany("INSERT OR IGNORE INTO companies VALUES (?,?,?);", companies)

    # 2. Baseline ------------------------------------------------------------
    cur.execute(
        "INSERT OR REPLACE INTO baselines (id, description, amount) VALUES (1, ?, ?);",
        (
            "Initial investment amount used for cumulative return calculations (31-Dec-2008)",
            100.0,
        ),
    )

    # 3. Cumulative returns ---------------------------------------------------
    cumulative_data = [
        # Edwards Lifesciences
        (1, 2009, 158.05),
        (1, 2010, 294.23),
        (1, 2011, 257.32),
        (1, 2012, 328.19),
        (1, 2013, 239.34),
        # S&P 500
        (2, 2009, 126.46),
        (2, 2010, 145.51),
        (2, 2011, 148.59),
        (2, 2012, 172.37),
        (2, 2013, 228.19),
        # S&P 500 Healthcare Equipment Index
        (3, 2009, 120.83),
        (3, 2010, 117.02),
        (3, 2011, 123.37),
        (3, 2012, 145.84),
        (3, 2013, 186.00),
        # Distractor companies with random values
        (4, 2009, 90.00),
        (4, 2010, 110.00),
        (4, 2011, 105.00),
        (4, 2012, 130.00),
        (4, 2013, 150.00),
        (5, 2009, 95.00),
        (5, 2010, 100.00),
        (5, 2011, 98.00),
        (5, 2012, 140.00),
        (5, 2013, 160.00),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO cumulative_returns (company_id, year, return) VALUES (?,?,?);",
        cumulative_data,
    )

    # 4. Special events — totally unrelated but adds noise -------------------
    events = [
        (1, 1, "2011-05-15", "Share split 2-for-1"),
        (2, 2, "2010-03-01", "Index rebalancing"),
        (3, 4, "2012-09-30", "Acquisition of subsidiary"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO special_events (id, company_id, event_date, description) VALUES (?,?,?,?);",
        events,
    )

    conn.commit()


def generate_database(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite finance database.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    if db_file.exists():
        db_file.unlink()  # ensure deterministic fresh generation

    generate_database(db_file)
    print(f"Augmented synthetic database generated at {db_file.resolve()}")


if __name__ == "__main__":
    main()
