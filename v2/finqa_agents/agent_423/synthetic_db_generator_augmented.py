import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds a richer SQLite database that embeds the information required to
solve the task (percentage change in the intrinsic value of stock options
exercised from 2009 ➔ 2010) but in a more convoluted schema, as well as a
large amount of additional, distracting data.

Schema Overview
===============
1. metrics
   --------
   metric_id     INTEGER PRIMARY KEY AUTOINCREMENT
   metric_name   TEXT    UNIQUE NOT NULL   -- machine-friendly snake_case
   description   TEXT                     -- human-readable description

2. metric_aliases
   --------------
   alias         TEXT    PRIMARY KEY       -- e.g. "intrinsic value of stock options exercised"
   metric_id     INTEGER NOT NULL         -- FK → metrics(metric_id)

   A metric may have multiple aliases to emulate varying disclosure labels.

3. metric_values
   -------------
   metric_id     INTEGER NOT NULL         -- FK → metrics(metric_id)
   year          INTEGER NOT NULL
   amount        REAL    NOT NULL         -- Value expressed in USD millions

   PRIMARY KEY (metric_id, year)

Populated Data (excerpt)
------------------------
• The *relevant* metric is
    metric_name  = "intrinsic_value_stock_options_exercised"
    aliases      = [
        "intrinsic value of stock options exercised",
        "intrinsic value – options exercised",
    ]
    values       = {2008: 99.1, 2009: 40.1, 2010: 62.7}

• Additional, irrelevant metrics are inserted for the same years to mislead
  naïve agents (fair value per share, expected life, etc.).

Execution
---------
python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------


def _execute_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script (helper for readability)."""
    conn.executescript(script)


# ----------------------------------------------------------------------------
# Core generation logic
# ----------------------------------------------------------------------------


def build_schema(conn: sqlite3.Connection):
    """Create the full augmented schema inside the provided connection."""
    schema_ddl = """
    PRAGMA foreign_keys = ON;

    -- ---------------------------------------------------------------------
    -- Main dictionary of metrics
    -- ---------------------------------------------------------------------
    CREATE TABLE IF NOT EXISTS metrics (
        metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        metric_name TEXT UNIQUE NOT NULL,
        description TEXT
    );

    -- ---------------------------------------------------------------------
    -- Alternative human labels / synonyms for each metric
    -- ---------------------------------------------------------------------
    CREATE TABLE IF NOT EXISTS metric_aliases (
        alias       TEXT PRIMARY KEY,
        metric_id   INTEGER NOT NULL,
        FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
    );

    -- ---------------------------------------------------------------------
    -- Time-series values of each metric (in USD millions when monetary)
    -- ---------------------------------------------------------------------
    CREATE TABLE IF NOT EXISTS metric_values (
        metric_id   INTEGER NOT NULL,
        year        INTEGER NOT NULL,
        amount      REAL    NOT NULL,
        PRIMARY KEY (metric_id, year),
        FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
    );
    """

    _execute_script(conn, schema_ddl)


# -------------------------------------------------------------------------
# Data insertion helpers
# -------------------------------------------------------------------------

def insert_metric(cur: sqlite3.Cursor, name: str, desc: str, aliases: List[str]) -> int:
    """Insert a metric and its aliases. Return metric_id."""
    cur.execute(
        "INSERT OR IGNORE INTO metrics (metric_name, description) VALUES (?, ?);",
        (name, desc),
    )
    cur.execute("SELECT metric_id FROM metrics WHERE metric_name = ?;", (name,))
    metric_id = cur.fetchone()[0]

    for alias in aliases:
        cur.execute(
            "INSERT OR IGNORE INTO metric_aliases (alias, metric_id) VALUES (?, ?);",
            (alias.lower(), metric_id),
        )
    return metric_id


def insert_values(cur: sqlite3.Cursor, metric_id: int, year_amount_pairs: List[Tuple[int, float]]):
    cur.executemany(
        "INSERT OR REPLACE INTO metric_values (metric_id, year, amount) VALUES (?, ?, ?);",
        [(metric_id, yr, amt) for yr, amt in year_amount_pairs],
    )


# ----------------------------------------------------------------------------
# Public entry point
# ----------------------------------------------------------------------------


def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    try:
        build_schema(conn)
        cur = conn.cursor()

        # --------------------------------------------------------------
        # Insert *target* metric first – intrinsic value of options exercised
        # --------------------------------------------------------------
        iv_metric_id = insert_metric(
            cur,
            name="intrinsic_value_stock_options_exercised",
            desc="Intrinsic value of stock options exercised during the fiscal year (USD millions).",
            aliases=[
                "intrinsic value of stock options exercised",
                "intrinsic value – options exercised",
                "intrinsic value options exercised",
            ],
        )
        insert_values(
            cur,
            iv_metric_id,
            [
                (2008, 99.1),
                (2009, 40.1),
                (2010, 62.7),
            ],
        )

        # --------------------------------------------------------------
        # Insert *distractor* metrics
        # --------------------------------------------------------------
        # 1. Weighted average risk-free rate
        rf_id = insert_metric(
            cur,
            name="weighted_average_risk_free_rate",
            desc="Weighted average risk-free Treasury interest rate used in option pricing model (percentage).",
            aliases=["weighted average risk-free interest rate"],
        )
        insert_values(cur, rf_id, [(2008, 1.89), (2009, 1.71), (2010, 2.35)])

        # 2. Expected life of option grants
        life_id = insert_metric(
            cur,
            name="expected_life_option_grants",
            desc="Expected life of option grants (years).",
            aliases=["expected life of option grants"],
        )
        insert_values(cur, life_id, [(2008, 4.0), (2009, 4.0), (2010, 4.6)])

        # 3. Weighted average expected volatility
        vol_id = insert_metric(
            cur,
            name="weighted_average_expected_volatility",
            desc="Weighted average expected volatility of underlying stock price (percentage).",
            aliases=["weighted average expected volatility"],
        )
        insert_values(cur, vol_id, [(2008, 29.10), (2009, 36.23), (2010, 37.14)])

        # 4. Dummy metric unrelated to stock options
        revenue_id = insert_metric(
            cur,
            name="total_revenue",
            desc="Total revenue for the fiscal year (USD billions).",
            aliases=["total revenue"],
        )
        insert_values(cur, revenue_id, [(2008, 1.5), (2009, 1.7), (2010, 1.9)])

        conn.commit()
    finally:
        conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point wrapper
# ----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multiple metrics and aliases."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file that will be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()