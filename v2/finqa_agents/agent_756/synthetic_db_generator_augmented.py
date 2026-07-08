import argparse
import sqlite3
import random
from typing import List, Tuple

"""
This augmented database generator creates a richer schema than the initial
version.  The goal is to force an agent to navigate several tables (metrics,
metric aliases, yearly metric values, etc.) and to ignore plenty of
irrelevant-but-plausible data that could act as traps.

Schema (all tables are dropped and recreated every time for determinism):
    metrics
        id              INTEGER PRIMARY KEY
        name            TEXT UNIQUE             -- canonical metric name

    metric_aliases
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        metric_id       INTEGER NOT NULL        -- FK -> metrics(id)
        alias           TEXT UNIQUE             -- alternative spellings

    yearly_metric_values
        year            INTEGER NOT NULL
        metric_id       INTEGER NOT NULL        -- FK -> metrics(id)
        value           REAL NOT NULL           -- stored in percentage form
        PRIMARY KEY (year, metric_id)

    stock_prices        -- completely irrelevant noise table
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        date            TEXT NOT NULL           -- ISO date
        close_price     REAL NOT NULL

The answer to the target question (percentage change in weighted average
risk-free interest rate from 2007 to 2008) is **still encoded** in the
`yearly_metric_values` table but now must be located via the `metrics` table.
Additional decoy metrics and years (including 2009) are inserted to increase
complexity.
"""

# ---------------------------------------------------------------------------
# Helper data ----------------------------------------------------------------

CANONICAL_METRICS: List[Tuple[int, str]] = [
    (1, "weighted average risk-free interest rate"),
    (2, "range of risk free interest rates – minimum"),
    (3, "range of risk free interest rates – maximum"),
    (4, "expected life of the shares"),
    (5, "expected annual dividends"),
]

# Aliases intentionally include common typos / spacing variants
METRIC_ALIASES: List[Tuple[int, str]] = [
    (1, "weighted avg risk-free rate"),
    (1, "weighted average rfr"),
    (2, "risk-free rate (min)"),
    (3, "risk-free rate (max)"),
    (4, "expected share life"),
]

# True values for the **canonical** metric id=1 (critical for the task)
TRUE_VALUES = {
    2006: 5.08,
    2007: 5.02,
    2008: 2.58,
}

# For every non-critical metric we will generate random plausible numbers so
# that the DB looks realistic but does not leak the answer.
RANDOM_YEARS = [2006, 2007, 2008, 2009]


def create_tables(cur: sqlite3.Cursor):
    cur.execute("DROP TABLE IF EXISTS yearly_metric_values;")
    cur.execute("DROP TABLE IF EXISTS metric_aliases;")
    cur.execute("DROP TABLE IF EXISTS metrics;")
    cur.execute("DROP TABLE IF EXISTS stock_prices;")

    cur.execute(
        """
        CREATE TABLE metrics (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_aliases (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            alias     TEXT UNIQUE NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_metric_values (
            year      INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL NOT NULL,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_prices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT NOT NULL,
            close_price REAL NOT NULL
        );
        """
    )


def populate_metrics(cur: sqlite3.Cursor):
    cur.executemany("INSERT INTO metrics (id, name) VALUES (?, ?);", CANONICAL_METRICS)
    cur.executemany("INSERT INTO metric_aliases (metric_id, alias) VALUES (?, ?);", METRIC_ALIASES)


def random_percentage(low: float, high: float) -> float:
    return round(random.uniform(low, high), 2)


def populate_yearly_metric_values(cur: sqlite3.Cursor):
    # Insert true data for metric id 1
    for yr, val in TRUE_VALUES.items():
        cur.execute(
            "INSERT INTO yearly_metric_values (year, metric_id, value) VALUES (?, ?, ?);",
            (yr, 1, val),
        )

    # Generate random (but consistent) values for decoy metrics
    for metric_id in [m[0] for m in CANONICAL_METRICS if m[0] != 1]:
        for yr in RANDOM_YEARS:
            cur.execute(
                "INSERT INTO yearly_metric_values (year, metric_id, value) VALUES (?, ?, ?);",
                (yr, metric_id, random_percentage(0.5, 40.0)),
            )


def populate_stock_prices(cur: sqlite3.Cursor):
    # Completely irrelevant synthetic price data (one per month for 2008-2009)
    for year in [2008, 2009]:
        for month in range(1, 13):
            date = f"{year}-{month:02d}-28"  # roughly month-end
            price = round(random.uniform(20, 70), 2)
            cur.execute(
                "INSERT INTO stock_prices (date, close_price) VALUES (?, ?);",
                (date, price),
            )


def create_augmented_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_metrics(cur)
    populate_yearly_metric_values(cur)
    populate_stock_prices(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
