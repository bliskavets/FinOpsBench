import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# ------------------------------
# Helper functions
# ------------------------------

def make_connection(db_path: str) -> sqlite3.Connection:
    """(Re)create an SQLite file and return an open connection."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def exec_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    cur.executemany(stmt, rows)


# ------------------------------
# Schema creation
# ------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        -- Core dimensional tables
        CREATE TABLE entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL -- e.g. 'company', 'index'
        );

        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL -- e.g. 'cumulative_total_return'
        );

        -- Fact table containing the actual values
        CREATE TABLE yearly_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )
    conn.commit()


# ------------------------------
# Data population helpers
# ------------------------------

def insert_entities(cur: sqlite3.Cursor) -> None:
    rows = [
        ("jpmorgan chase", "company"),
        ("kbw bank index", "index"),
        ("s&p financial index", "index"),
        ("s&p 500 index", "index"),
        # Irrelevant / noisy entities to increase difficulty
        ("wells fargo", "company"),
        ("citigroup", "company"),
        ("bank of america", "company"),
        ("random diversified index", "index"),
    ]
    exec_many(cur, "INSERT INTO entities (name, category) VALUES (?, ?);", rows)


def insert_metrics(cur: sqlite3.Cursor) -> None:
    rows = [
        ("cumulative_total_return",),
        ("closing_price",),
        ("dividend_yield",),
    ]
    exec_many(cur, "INSERT INTO metrics (name) VALUES (?);", rows)


def _get_id(cur: sqlite3.Cursor, table: str, name: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    (row_id,) = cur.fetchone()
    return row_id


def insert_performance(cur: sqlite3.Cursor):
    # Helper dict to quickly retrieve ids
    entity_ids = {
        name: _get_id(cur, "entities", name)
        for name in [
            "jpmorgan chase",
            "kbw bank index",
            "s&p financial index",
            "s&p 500 index",
            "wells fargo",
            "citigroup",
            "bank of america",
            "random diversified index",
        ]
    }
    metric_ids = {
        name: _get_id(cur, "metrics", name)
        for name in ["cumulative_total_return", "closing_price", "dividend_yield"]
    }

    rows = []

    # Core data required to answer the question – exact figures from scenario
    core_values = {
        "jpmorgan chase": [100.00, 109.88, 119.07, 160.23, 203.07, 189.57],
        "kbw bank index": [100.00, 109.36, 109.90, 141.23, 167.49, 137.82],
        "s&p financial index": [100.00, 115.18, 113.38, 139.17, 169.98, 147.82],
        "s&p 500 index": [100.00, 113.68, 115.24, 129.02, 157.17, 150.27],
    }
    years = [2013, 2014, 2015, 2016, 2017, 2018]

    for entity_name, yearly_vals in core_values.items():
        for yr, val in zip(years, yearly_vals):
            rows.append(
                (
                    entity_ids[entity_name],
                    yr,
                    metric_ids["cumulative_total_return"],
                    val,
                )
            )

    # Add noisy data: random metrics & years for other entities
    rng = random.Random(42)
    other_entities = [
        "wells fargo",
        "citigroup",
        "bank of america",
        "random diversified index",
    ]
    other_years = list(range(2010, 2021))
    for ename in other_entities:
        for yr in other_years:
            # Populate all three metrics with pseudo-random but plausible values
            base = rng.uniform(50.0, 250.0)
            rows.extend(
                [
                    (
                        entity_ids[ename],
                        yr,
                        metric_ids["cumulative_total_return"],
                        round(base * rng.uniform(0.8, 1.2), 2),
                    ),
                    (
                        entity_ids[ename],
                        yr,
                        metric_ids["closing_price"],
                        round(base * rng.uniform(0.4, 1.0), 2),
                    ),
                    (
                        entity_ids[ename],
                        yr,
                        metric_ids["dividend_yield"],
                        round(rng.uniform(0.5, 5.0), 2),
                    ),
                ]
            )

    # Additional metrics for main entities to act as decoys
    decoy_metrics = ["closing_price", "dividend_yield"]
    for ename in core_values.keys():
        for yr in years:
            for m in decoy_metrics:
                rows.append(
                    (
                        entity_ids[ename],
                        yr,
                        metric_ids[m],
                        # some arbitrary yet deterministic numbers
                        round((yr - 2000) * (1 if m == "closing_price" else 0.1), 2),
                    )
                )

    exec_many(
        cur,
        """
        INSERT INTO yearly_performance (entity_id, year, metric_id, value)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )


# ------------------------------
# Main entry point
# ------------------------------

def main(output: str):
    conn = make_connection(output)
    create_schema(conn)
    cur = conn.cursor()

    insert_entities(cur)
    insert_metrics(cur)
    insert_performance(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file. Defaults to 'synthetic_finance.db'.",
    )
    args = parser.parse_args()

    main(args.output)
