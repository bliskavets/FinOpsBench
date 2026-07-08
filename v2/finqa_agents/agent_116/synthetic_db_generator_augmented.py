import argparse
import os
import sqlite3
from datetime import date

"""
Augmented Synthetic Database Generator
======================================
This script builds a richer SQLite database than the minimal one created in
`synthetic_db_generator.py`.  The goal is to force agents to reason through a
normalised schema, extra rows, and irrelevant tables while *still* preserving a
path to obtain the correct answer (the lowest first-year return).

Schema Overview
---------------
1. entities
   id INTEGER PRIMARY KEY AUTOINCREMENT
   name TEXT UNIQUE NOT NULL              -- e.g. "hum", "s&p 500"
   category TEXT                          -- arbitrary grouping (company, index …)

2. calendar_dates
   id INTEGER PRIMARY KEY AUTOINCREMENT
   cal_date TEXT UNIQUE NOT NULL          -- ISO, e.g. "2013-12-31"

3. metrics
   id INTEGER PRIMARY KEY AUTOINCREMENT
   code TEXT UNIQUE NOT NULL              -- e.g. "total_return_value", "dividend_yield"
   description TEXT

4. valuations
   id INTEGER PRIMARY KEY AUTOINCREMENT
   entity_id INTEGER NOT NULL
   date_id INTEGER NOT NULL
   metric_id INTEGER NOT NULL
   value REAL NOT NULL
   FOREIGN KEY(entity_id)   REFERENCES entities(id)
   FOREIGN KEY(date_id)     REFERENCES calendar_dates(id)
   FOREIGN KEY(metric_id)   REFERENCES metrics(id)

5. economic_indicators  (completely irrelevant noise table)
   id INTEGER PRIMARY KEY AUTOINCREMENT
   indicator TEXT NOT NULL
   date TEXT NOT NULL
   value REAL NOT NULL
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_connection(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)) or ".", exist_ok=True)
    return sqlite3.connect(db_path)


def _init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT
        );

        CREATE TABLE IF NOT EXISTS calendar_dates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cal_date TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS valuations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id INTEGER NOT NULL,
            date_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(entity_id)   REFERENCES entities(id),
            FOREIGN KEY(date_id)     REFERENCES calendar_dates(id),
            FOREIGN KEY(metric_id)   REFERENCES metrics(id)
        );

        CREATE TABLE IF NOT EXISTS economic_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            indicator TEXT NOT NULL,
            date TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()

###############################################################################
# Data population                                                             #
###############################################################################

def _populate_entities(cur):
    entities = [
        ("hum", "company"),
        ("s&p 500", "broad_index"),
        ("peer group", "sector_index"),
        ("alpha corp", "company"),       # distracting entity (>14% return)
        ("gamma inc", "company"),        # distracting entity (>14% return)
    ]
    cur.executemany("INSERT INTO entities (name, category) VALUES (?, ?)", entities)


def _populate_calendar_dates(cur):
    # Include a wider range of dates to introduce noise
    dates = [f"{year}-12-31" for year in range(2010, 2020)]
    cur.executemany("INSERT INTO calendar_dates (cal_date) VALUES (?)", [(d,) for d in dates])


def _populate_metrics(cur):
    metrics = [
        ("total_return_value", "Investment value assuming $100 initial and reinvested dividends"),
        ("dividend_yield", "Annual dividend yield percentage"),
        ("closing_price", "Stock closing price on the date")
    ]
    cur.executemany("INSERT INTO metrics (code, description) VALUES (?, ?)", metrics)


def _id_lookup(cur, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    r = cur.fetchone()
    return r[0] if r else None


def _populate_valuations(cur):
    # Core data (same as minimal version + extra entities)
    value_series = {
        "hum":        [100, 140, 176, 202, 247, 287],
        "s&p 500":    [100, 114, 115, 129, 157, 150],
        "peer group": [100, 128, 135, 137, 173, 191],
        "alpha corp": [100, 150, 160, 170, 180, 190],  # 50% first-year return
        "gamma inc":  [100, 120, 125, 130, 140, 155],  # 20% first-year return
    }
    years = [2013, 2014, 2015, 2016, 2017, 2018]

    metric_id = _id_lookup(cur, "metrics", "code", "total_return_value")

    for entity_name, values in value_series.items():
        entity_id = _id_lookup(cur, "entities", "name", entity_name)
        for yr, val in zip(years, values):
            date_id = _id_lookup(cur, "calendar_dates", "cal_date", f"{yr}-12-31")
            cur.execute(
                """
                INSERT INTO valuations (entity_id, date_id, metric_id, value)
                VALUES (?, ?, ?, ?)
                """,
                (entity_id, date_id, metric_id, float(val))
            )

    # Add irrelevant valuations for other metrics to increase search space
    other_metric_ids = [
        _id_lookup(cur, "metrics", "code", "dividend_yield"),
        _id_lookup(cur, "metrics", "code", "closing_price")
    ]
    for metric in other_metric_ids:
        for entity_id in [1, 2, 3, 4, 5]:  # assumes sequential ids from earlier insert
            for yr in years:
                date_id = _id_lookup(cur, "calendar_dates", "cal_date", f"{yr}-12-31")
                cur.execute(
                    "INSERT INTO valuations (entity_id, date_id, metric_id, value) VALUES (?, ?, ?, ?)",
                    (entity_id, date_id, metric, 0.0)  # placeholder noise
                )


def _populate_economic_indicators(cur):
    indicators = ["cpi", "unemployment_rate", "gdp_growth"]
    for ind in indicators:
        for yr in range(2010, 2020):
            cur.execute(
                "INSERT INTO economic_indicators (indicator, date, value) VALUES (?, ?, ?)",
                (ind, f"{yr}-12-31", 0.0)
            )


def _populate_all(conn: sqlite3.Connection):
    cur = conn.cursor()
    _populate_entities(cur)
    _populate_calendar_dates(cur)
    _populate_metrics(cur)
    _populate_valuations(cur)
    _populate_economic_indicators(cur)
    conn.commit()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Create augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite file to create/overwrite.")
    args = parser.parse_args()

    # Remove existing db if present to ensure a clean slate
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = _create_connection(args.output)
    try:
        _init_schema(conn)
        _populate_all(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
