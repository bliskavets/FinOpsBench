import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This *augmented* DB generator intentionally constructs a more elaborate schema
than the minimal one used in the initial environment.  The added indirection
(e.g. separate meta, alias and value tables, plus extra – mostly irrelevant –
data rows) forces an agent to traverse multiple hops before it can obtain
exactly the three annual dividend-yield figures for 2016-2018.

Schema ----------------------------------------------------------
1. metric_meta
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   metric_code   TEXT    UNIQUE NOT NULL      -- e.g. "DIV_YIELD"
   metric_name   TEXT    NOT NULL             -- human-readable
   description   TEXT

2. metric_aliases
   alias         TEXT PRIMARY KEY            -- e.g. "dividend_yield"
   metric_id     INTEGER NOT NULL            -- FK → metric_meta.id

3. yearly_metric_values
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   metric_id     INTEGER NOT NULL            -- FK → metric_meta.id
   year          INTEGER NOT NULL            -- 4-digit calendar year
   time_frame    TEXT    NOT NULL            -- "annual", "Q1", "Q2", …
   value         REAL    NOT NULL            -- stored as pure number (e.g. 3.884)
   unit          TEXT                        -- "%", "ratio", etc.

Only *one* of the many rows that reference a given year & metric is the true
“annual” value; the remaining rows are quarterly noise meant to distract naive
strategies.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _exec_many(cursor: sqlite3.Cursor, sql: str, data: List[Tuple]):
    """Tiny wrapper around cursor.executemany that keeps the code tidy."""
    cursor.executemany(sql, data)

# ---------------------------------------------------------------------------
# Core builder
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Create tables
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE metric_meta (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_code  TEXT UNIQUE NOT NULL,
            metric_name  TEXT NOT NULL,
            description  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_aliases (
            alias      TEXT PRIMARY KEY,
            metric_id  INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metric_meta(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_metric_values (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            time_frame  TEXT NOT NULL,
            value       REAL NOT NULL,
            unit        TEXT,
            FOREIGN KEY (metric_id) REFERENCES metric_meta(id)
        );
        """
    )

    # -------------------------------------------------------------------
    # Insert metric metadata & aliases
    # -------------------------------------------------------------------
    metrics = [
        ("DIV_YIELD", "Dividend Yield", "Annual dividend yield expressed as a percentage."),
        ("RISK_FREE_RATE", "Risk-free Rate", "Nominal risk-free rate used for valuation models."),
        ("VOL", "Volatility", "Historical annualised volatility."),
    ]
    _exec_many(cur, "INSERT INTO metric_meta (metric_code, metric_name, description) VALUES (?, ?, ?);", metrics)

    # Retrieve generated IDs so that we can create related rows
    cur.execute("SELECT id, metric_code FROM metric_meta;")
    id_lookup = {code: mid for (mid, code) in cur.fetchall()}

    # Aliases (multiple for each metric to encourage extra steps)
    aliases = [
        ("dividend_yield", id_lookup["DIV_YIELD"]),
        ("div_yield", id_lookup["DIV_YIELD"]),
        ("dy", id_lookup["DIV_YIELD"]),
        ("risk_free_rate", id_lookup["RISK_FREE_RATE"]),
        ("rfr", id_lookup["RISK_FREE_RATE"]),
        ("volatility", id_lookup["VOL"]),
        ("vol", id_lookup["VOL"]),
    ]
    _exec_many(cur, "INSERT INTO metric_aliases (alias, metric_id) VALUES (?, ?);", aliases)

    # -------------------------------------------------------------------
    # Insert *multiple* yearly values per metric to increase noise
    # -------------------------------------------------------------------
    annual_dividend = [  # the authoritative annual rows
        (id_lookup["DIV_YIELD"], 2016, "annual", 3.634, "%"),
        (id_lookup["DIV_YIELD"], 2017, "annual", 3.573, "%"),
        (id_lookup["DIV_YIELD"], 2018, "annual", 3.884, "%"),
    ]

    # Some quarterly (distractor) rows — values intentionally *close*, yet below the annual
    quarterly_dividend_noise = []
    for yr, base in [(2016, 3.5), (2017, 3.4), (2018, 3.7)]:
        for q, bump in zip(["Q1", "Q2", "Q3", "Q4"], [0.00, 0.04, 0.08, 0.02]):
            quarterly_dividend_noise.append((id_lookup["DIV_YIELD"], yr, q, base + bump, "%"))

    # Other metrics (risk-free, volatility) across multiple years to increase table size
    risk_free_annual = [
        (id_lookup["RISK_FREE_RATE"], 2016, "annual", 1.05, "%"),
        (id_lookup["RISK_FREE_RATE"], 2017, "annual", 1.20, "%"),
        (id_lookup["RISK_FREE_RATE"], 2018, "annual", 1.88, "%"),
    ]

    volatility_annual = [
        (id_lookup["VOL"], 2016, "annual", 18.9, "%"),
        (id_lookup["VOL"], 2017, "annual", 20.6, "%"),
        (id_lookup["VOL"], 2018, "annual", 16.3, "%"),
    ]

    all_rows = annual_dividend + quarterly_dividend_noise + risk_free_annual + volatility_annual

    _exec_many(
        cur,
        "INSERT INTO yearly_metric_values (metric_id, year, time_frame, value, unit) VALUES (?, ?, ?, ?, ?);",
        all_rows,
    )

    # Persist
    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB with extra complexity.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination SQLite database file")
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()