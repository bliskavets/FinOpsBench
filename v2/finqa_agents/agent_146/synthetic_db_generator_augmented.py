"""synthetic_db_generator_augmented.py

Augmented version of the synthetic-finance database generator.  The goal is to
produce a more complex schema and extra, potentially distracting, data while
keeping the information required to answer the question accessible (albeit in
more hops).

Schema
------
1. metrics
   • metric_id   INTEGER  PRIMARY KEY
   • name        TEXT     UNIQUE – e.g. "tier_1_capital"
   • description TEXT

2. capital_values
   • metric_id        INTEGER  REFERENCES metrics(metric_id)
   • year             INTEGER
   • value_millions   REAL
   • PRIMARY KEY (metric_id, year)

3. currency_rates         [ *distractor* ]
   • year     INTEGER
   • currency TEXT        – e.g. "EUR"
   • rate     REAL        – USD → currency conversion rate
   • PRIMARY KEY (year, currency)

4. adjustments            [ *distractor* ]
   • adj_id    INTEGER PRIMARY KEY
   • metric_id INTEGER  REFERENCES metrics(metric_id)
   • year      INTEGER
   • amount    REAL     – immaterial figures not needed for the answer

Only the first two tables are required for the correct computation, but the
others are added to lengthen the schema and lure naïve agents down the wrong
path.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Core data required for the task (taken from the narrative).
# ---------------------------------------------------------------------------
TIER1_2013 = 72_471  # USD millions
TIER1_2012 = 66_977

# Additional, irrelevant capital metrics & data (noise).
OTHER_METRICS = {
    "tier_2_capital": {
        2013: 13_632,
        2012: 13_429,
        2011: 13_100,
    },
    "total_capital": {
        2013: 86_103,
        2012: 80_406,
        2011: 78_900,
    },
    "risk_weighted_assets": {
        2013: 433_226,
        2012: 399_928,
        2011: 380_000,
    },
}

# Currency rates (USD → currency) – 100 % irrelevant to the answer.
CURRENCY_RATES = [
    (2013, "EUR", 0.78),
    (2012, "EUR", 0.77),
    (2013, "JPY", 97.6),
    (2012, "JPY", 79.8),
]

# Miscellaneous useless adjustments so the DB looks more realistic.
ADJUSTMENTS_ROWS = [
    # (metric_name, year, amount)
    ("tier_1_capital", 2013, -15.0),  # immaterial rounding adj.
    ("total_capital", 2012, +25.0),
]


# ---------------------------------------------------------------------------
# Helper functions for populating the DB.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS adjustments;
        DROP TABLE IF EXISTS currency_rates;
        DROP TABLE IF EXISTS capital_values;
        DROP TABLE IF EXISTS metrics;

        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE capital_values (
            metric_id      INTEGER NOT NULL REFERENCES metrics(metric_id),
            year           INTEGER NOT NULL,
            value_millions REAL    NOT NULL,
            PRIMARY KEY (metric_id, year)
        );

        CREATE TABLE currency_rates (
            year     INTEGER NOT NULL,
            currency TEXT    NOT NULL,
            rate     REAL    NOT NULL,
            PRIMARY KEY (year, currency)
        );

        CREATE TABLE adjustments (
            adj_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL REFERENCES metrics(metric_id),
            year      INTEGER NOT NULL,
            amount    REAL    NOT NULL
        );
        """
    )
    conn.commit()


def insert_core_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1️⃣  Insert the metrics.
    metrics = [
        ("tier_1_capital", "Tier-1 regulatory capital in USD millions"),
    ] + [
        (name, f"Synthetic value for {name.replace('_', ' ')}")
        for name in OTHER_METRICS.keys()
    ]

    cur.executemany("INSERT INTO metrics (name, description) VALUES (?, ?);", metrics)

    # Map name → id for FK inserts later.
    cur.execute("SELECT metric_id, name FROM metrics;")
    metric_id_map = {name: m_id for m_id, name in cur.fetchall()}

    # 2️⃣  Capital values.
    capital_rows = [
        (metric_id_map["tier_1_capital"], 2013, TIER1_2013),
        (metric_id_map["tier_1_capital"], 2012, TIER1_2012),
    ]

    # Add noisy rows for other metrics and years.
    for metric_name, yearly_vals in OTHER_METRICS.items():
        for yr, val in yearly_vals.items():
            capital_rows.append((metric_id_map[metric_name], yr, val))

    cur.executemany(
        "INSERT INTO capital_values (metric_id, year, value_millions) VALUES (?, ?, ?);",
        capital_rows,
    )

    # 3️⃣  Currency rates.
    cur.executemany(
        "INSERT INTO currency_rates (year, currency, rate) VALUES (?, ?, ?);",
        CURRENCY_RATES,
    )

    # 4️⃣  Adjustments (link back to metric_id).
    adj_rows = [
        (metric_id_map[m_name], year, amt) for m_name, year, amt in ADJUSTMENTS_ROWS
    ]
    cur.executemany(
        "INSERT INTO adjustments (metric_id, year, amount) VALUES (?, ?, ?);",
        adj_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def main():  # pragma: no cover
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_core_data(conn)
        print(f"Augmented synthetic DB created at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
