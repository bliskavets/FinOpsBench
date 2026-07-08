import argparse
import os
import sqlite3
from random import uniform, randint
from datetime import datetime, timedelta

"""synthetic_db_generator_augmented.py

This *augmented* database is intentionally more elaborate than the minimal version used
in the basic environment.  The goal is to force an autonomous agent to navigate a richer
schema that contains both relevant and distracting information.

Schema overview
---------------
• industries(id, name)                                   – sector / industry lookup
• companies(id, ticker, name, industry_id)               – entities we track (both stocks & indices)
• company_aliases(id, company_id, alias)                 – alternative spellings the agent might
                                                          discover and attempt to resolve
• cumulative_returns(id, company_id, as_of_date, value)  – year-end “$100 basis” cumulative returns
• daily_prices(id, company_id, trade_date, close_price)  – irrelevant noise (not needed for the
                                                          correct plan)
• corporate_actions(id, company_id, action_date, action_type, details)
                                                        – another distractor table

Only the *cumulative_returns* table is strictly required to answer the question but the other
objects are present to increase the search space.
"""

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def _wipe_existing(path: str):
    if os.path.exists(path):
        os.remove(path)


def _connect(path: str) -> sqlite3.Connection:
    return sqlite3.connect(path)


# --------------------------------------------------------------------------------------
# Table creation
# --------------------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE industries (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE companies (
            id           INTEGER PRIMARY KEY,
            ticker       TEXT NOT NULL UNIQUE,
            name         TEXT NOT NULL,
            industry_id  INTEGER,
            FOREIGN KEY(industry_id) REFERENCES industries(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE company_aliases (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            alias       TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id           INTEGER PRIMARY KEY,
            company_id   INTEGER NOT NULL,
            as_of_date   TEXT    NOT NULL, -- YYYY-MM-DD (year end)
            value        REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE daily_prices (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            trade_date  TEXT    NOT NULL,
            close_price REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE corporate_actions (
            id            INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL,
            action_date   TEXT    NOT NULL,
            action_type   TEXT    NOT NULL,
            details       TEXT,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    conn.commit()

# --------------------------------------------------------------------------------------
# Seeding helpers
# --------------------------------------------------------------------------------------

def _seed_industries(conn: sqlite3.Connection):
    industries = [
        (1, "Containers & Packaging"),
        (2, "Broad Market Index"),
        (3, "Diversified Industrials"),
    ]
    conn.executemany("INSERT INTO industries(id, name) VALUES (?, ?);", industries)
    conn.commit()


def _seed_companies(conn: sqlite3.Connection):
    companies = [
        (1, "BALL", "Ball Corporation", 1),
        (2, "DJPACK", "DJ US Containers & Packaging", 2),
        (3, "SPX", "S&P 500", 2),
        # Irrelevant extra entities
        (4, "ACME", "Acme Manufacturing", 3),
        (5, "GLOB", "Globex Corp.", 3),
    ]
    conn.executemany(
        "INSERT INTO companies(id, ticker, name, industry_id) VALUES (?, ?, ?, ?);",
        companies,
    )
    conn.commit()


def _seed_aliases(conn: sqlite3.Connection):
    aliases = [
        (1, 1, "Ball Corp."),
        (2, 1, "Ball Corporation"),  # duplicate canonical to mimic messy data
        (3, 4, "Acme Mfg"),
    ]
    conn.executemany(
        "INSERT INTO company_aliases(id, company_id, alias) VALUES (?, ?, ?);",
        aliases,
    )
    conn.commit()


def _seed_cumulative_returns(conn: sqlite3.Connection):
    # Ball Corporation correct figures
    ball_returns = [
        (1, 1, "2006-12-31", 100.00),
        (2, 1, "2007-12-31", 104.05),
        (3, 1, "2008-12-31", 97.04),
        (4, 1, "2009-12-31", 121.73),
        (5, 1, "2010-12-31", 161.39),
        (6, 1, "2011-12-31", 170.70),
    ]

    # Index figures (noise but plausible)
    dj_returns = [
        (7, 2, "2006-12-31", 100.00),
        (8, 2, "2007-12-31", 106.73),
        (9, 2, "2008-12-31", 66.91),
        (10, 2, "2009-12-31", 93.98),
        (11, 2, "2010-12-31", 110.23),
        (12, 2, "2011-12-31", 110.39),
    ]

    sp_returns = [
        (13, 3, "2006-12-31", 100.00),
        (14, 3, "2007-12-31", 105.49),
        (15, 3, "2008-12-31", 66.46),
        (16, 3, "2009-12-31", 84.05),
        (17, 3, "2010-12-31", 96.71),
        (18, 3, "2011-12-31", 98.75),
    ]

    # Irrelevant company cumulative returns (random)
    extra_returns = []
    id_counter = 19
    for company_id in (4, 5):
        base = 100.0
        for year in range(2006, 2013):
            date = f"{year}-12-31"
            # Simulate some random performance
            if year == 2006:
                value = 100.00
            else:
                # ±30% each year
                value = round(base * uniform(0.7, 1.3), 2)
            extra_returns.append((id_counter, company_id, date, value))
            id_counter += 1
            base = value

    conn.executemany(
        "INSERT INTO cumulative_returns(id, company_id, as_of_date, value) VALUES (?, ?, ?, ?);",
        ball_returns + dj_returns + sp_returns + extra_returns,
    )
    conn.commit()


def _seed_daily_prices(conn: sqlite3.Connection):
    # Pure noise – 1 month of synthetic prices for each company
    cur = conn.cursor()
    start = datetime(2011, 12, 1)
    for company_id in range(1, 6):
        price = uniform(50, 150)
        for i in range(31):  # December 2011
            date = start + timedelta(days=i)
            price = round(price * uniform(0.98, 1.02), 2)
            cur.execute(
                "INSERT INTO daily_prices(company_id, trade_date, close_price) VALUES (?, ?, ?);",
                (company_id, date.strftime("%Y-%m-%d"), price),
            )
    conn.commit()


def _seed_corporate_actions(conn: sqlite3.Connection):
    actions = [
        (1, 1, "2010-05-01", "Dividend", "Quarterly dividend $0.10"),
        (2, 4, "2009-03-15", "Stock Split", "2-for-1 split"),
    ]
    conn.executemany(
        "INSERT INTO corporate_actions(id, company_id, action_date, action_type, details) VALUES (?, ?, ?, ?, ?);",
        actions,
    )
    conn.commit()


# --------------------------------------------------------------------------------------
# Main generator routine
# --------------------------------------------------------------------------------------

def generate_augmented_db(path: str):
    _wipe_existing(path)
    conn = _connect(path)
    try:
        _create_schema(conn)
        _seed_industries(conn)
        _seed_companies(conn)
        _seed_aliases(conn)
        _seed_cumulative_returns(conn)
        _seed_daily_prices(conn)
        _seed_corporate_actions(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
