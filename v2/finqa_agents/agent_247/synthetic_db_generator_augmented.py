import argparse
import sqlite3
import random
from typing import List, Tuple

"""
Augmented synthetic database generator for the financial scenario.

Compared to the minimal version, we significantly enrich the schema and add
irrelevant (distractor) data so that an agent needs to navigate a more complex
relational structure in order to recover the risk-free interest rate figures.

Schema
------
1. sources
       source_id     INTEGER PRIMARY KEY
       description   TEXT

2. indicators
       indicator_id  INTEGER PRIMARY KEY
       name          TEXT UNIQUE              -- canonical name (e.g. "risk-free interest rate")
       category      TEXT                     -- e.g. "option-pricing assumption"
       default_unit  TEXT                     -- e.g. "percent"

3. indicator_aliases
       alias         TEXT PRIMARY KEY         -- alternate names that might appear in reports
       indicator_id  INTEGER NOT NULL         -- FK → indicators.indicator_id

4. indicator_values
       indicator_id  INTEGER NOT NULL         -- FK → indicators.indicator_id
       year          INTEGER NOT NULL
       value         REAL NOT NULL
       unit          TEXT NOT NULL            -- the unit the value is expressed in
       source_id     INTEGER NOT NULL         -- FK → sources.source_id
       PRIMARY KEY (indicator_id, year, source_id)

The answer to the target question can still be obtained by:
   1) finding the canonical indicator_id for "risk-free interest rate" (possibly
      via the alias table), then
   2) selecting the values for years 2004 and 2006 in indicator_values.

We additionally insert many other indicators and random yearly values to make
simple table scans less attractive.
"""


###############################################################################
# Helper functions                                                             #
###############################################################################


def exec_many(conn: sqlite3.Connection, sql: str, params: List[Tuple]):
    """Helper around executemany with commit."""
    cur = conn.cursor()
    cur.executemany(sql, params)
    conn.commit()


###############################################################################
# Schema creation                                                              #
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sources (
            source_id    INTEGER PRIMARY KEY,
            description  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indicators (
            indicator_id INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            category     TEXT,
            default_unit TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indicator_aliases (
            alias        TEXT PRIMARY KEY,
            indicator_id INTEGER NOT NULL,
            FOREIGN KEY(indicator_id) REFERENCES indicators(indicator_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indicator_values (
            indicator_id INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            value        REAL NOT NULL,
            unit         TEXT NOT NULL,
            source_id    INTEGER NOT NULL,
            PRIMARY KEY (indicator_id, year, source_id),
            FOREIGN KEY(indicator_id) REFERENCES indicators(indicator_id),
            FOREIGN KEY(source_id)    REFERENCES sources(source_id)
        );
        """
    )

    conn.commit()


###############################################################################
# Data population                                                             #
###############################################################################

def populate_sources(conn: sqlite3.Connection):
    """Insert a handful of dummy data sources."""
    sources = [
        (1, "Annual report extracted table"),
        (2, "Third-party financial dataset"),
        (3, "Legacy archival record")
    ]
    exec_many(conn, "INSERT OR IGNORE INTO sources (source_id, description) VALUES (?, ?);", sources)


def populate_indicators(conn: sqlite3.Connection):
    """Insert canonical indicators relevant and irrelevant to the task."""
    indicators = [
        (1, "risk-free interest rate", "option-pricing assumption", "percent"),
        (2, "dividend yield",           "option-pricing assumption", "percent"),
        (3, "expected volatility",      "option-pricing assumption", "percent"),
        (4, "expected option life",     "option-pricing assumption", "years"),
        (5, "inflation rate",           "macroeconomic",            "percent"),
        (6, "gdp growth",               "macroeconomic",            "percent"),
    ]
    exec_many(
        conn,
        "INSERT OR IGNORE INTO indicators (indicator_id, name, category, default_unit) VALUES (?, ?, ?, ?);",
        indicators,
    )

    # Aliases (only one for risk-free yet add noise for others)
    aliases = [
        ("risk free interest rate", 1),  # no hyphen alias
        ("risk-free rate",           1),
        ("rf rate",                  1),
        ("dividend-yield",           2),
        ("volatility",               3),
        ("opt life",                 4),
        ("cpi inflation",            5),
    ]
    exec_many(conn, "INSERT OR IGNORE INTO indicator_aliases (alias, indicator_id) VALUES (?, ?);", aliases)


def populate_indicator_values(conn: sqlite3.Connection):
    """Insert realistic and distractor yearly values for all indicators."""
    cur = conn.cursor()

    # True values for the target indicator (indicator_id=1)
    true_values = [
        (1, 2004, 3.02, "percent", 1),
        (1, 2005, 4.19, "percent", 1),
        (1, 2006, 4.60, "percent", 1),
    ]

    # Add alternative source rows with slightly different (but irrelevant) values
    alt_values = [
        (1, 2004, 3.01, "percent", 2),
        (1, 2005, 4.20, "percent", 2),
        (1, 2006, 4.61, "percent", 2),
    ]

    values = true_values + alt_values

    # Generate random noise for other indicators across years 2000-2008
    random.seed(42)
    for indicator_id in (2, 3, 4, 5, 6):
        for year in range(2000, 2009):
            # Skip if we might want to later add specific rows
            base = random.uniform(1, 10)
            # different unit for expected option life
            unit = "years" if indicator_id == 4 else "percent"
            values.append((indicator_id, year, round(base + random.random(), 2), unit, random.choice([1, 2, 3])))

    exec_many(
        conn,
        "INSERT OR IGNORE INTO indicator_values (indicator_id, year, value, unit, source_id) VALUES (?, ?, ?, ?, ?);",
        values,
    )


def populate_data(conn: sqlite3.Connection):
    populate_sources(conn)
    populate_indicators(conn)
    populate_indicator_values(conn)


###############################################################################
# Main entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
