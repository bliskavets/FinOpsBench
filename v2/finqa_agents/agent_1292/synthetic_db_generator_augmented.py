import argparse
import sqlite3
import os
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a richer / more-normalized synthetic SQLite database that
*still* contains the information needed to answer the question, but spreads it
across several related tables and sprinkles in plenty of distractors so that an
agent must take a multi-hop path (via the tools we will later expose) to arrive
at the correct numbers.

Schema overview
===============
1. financial_metrics
   id INTEGER  PRIMARY KEY
   name TEXT   UNIQUE NOT NULL                -- canonical metric name

2. metric_aliases   (a metric can have many aliases)
   alias TEXT  PRIMARY KEY
   metric_id INTEGER  REFERENCES financial_metrics(id)

3. yearly_financials
   metric_id INTEGER  REFERENCES financial_metrics(id)
   year      INTEGER
   amount_millions INTEGER                -- value in millions of USD
   PRIMARY KEY (metric_id, year)

4. business_units  (adds noise – values per business unit that are NOT relevant)
   id INTEGER PRIMARY KEY
   unit_name TEXT UNIQUE NOT NULL

5. unit_financials  (noise)
   business_unit_id INTEGER  REFERENCES business_units(id)
   metric_id        INTEGER  REFERENCES financial_metrics(id)
   year INTEGER
   amount_millions INTEGER
   PRIMARY KEY (business_unit_id, metric_id, year)

Only tables (1)–(3) are required for the correct answer, but (4) & (5) make the
database more realistic and provide tempting false trails.
"""

def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


# ---------------------------------------------------------------------------
# Helper functions to populate distractor data
# ---------------------------------------------------------------------------

def _random_amount(low: int = 1, high: int = 5000) -> int:
    return random.randint(low, high)


def _insert_distractor_metrics(cur: sqlite3.Cursor, n: int = 15) -> List[int]:
    """Insert *n* random metric names and return a list of their IDs."""
    distractor_ids = []
    for i in range(n):
        metric_name = f"distractor metric {i+1}"
        cur.execute("INSERT INTO financial_metrics (name) VALUES (?)", (metric_name,))
        metric_id = cur.lastrowid
        distractor_ids.append(metric_id)

        # add a couple of aliases for each
        for j in range(random.randint(1, 3)):
            alias = f"alias_{i+1}_{j+1}"
            cur.execute("INSERT INTO metric_aliases (alias, metric_id) VALUES (?, ?)", (alias, metric_id))
    return distractor_ids


def _populate_yearly_values(cur: sqlite3.Cursor, metric_ids: List[int], years: List[int]):
    for metric_id in metric_ids:
        for year in years:
            cur.execute(
                "INSERT INTO yearly_financials (metric_id, year, amount_millions) VALUES (?,?,?)",
                (metric_id, year, _random_amount()),
            )


def _create_business_units(cur: sqlite3.Cursor, n_units: int = 5) -> List[int]:
    unit_ids = []
    for i in range(n_units):
        unit_name = f"BusinessUnit_{i+1}"
        cur.execute("INSERT INTO business_units (unit_name) VALUES (?)", (unit_name,))
        unit_ids.append(cur.lastrowid)
    return unit_ids


def _populate_unit_financials(cur: sqlite3.Cursor, unit_ids: List[int], metric_ids: List[int], years: List[int]):
    for unit_id in unit_ids:
        for metric_id in metric_ids:
            for year in years:
                # Random sparse insertion to mimic real world sparsity
                if random.random() < 0.4:
                    cur.execute(
                        "INSERT INTO unit_financials (business_unit_id, metric_id, year, amount_millions) "
                        "VALUES (?,?,?,?)",
                        (unit_id, metric_id, year, _random_amount()),
                    )


# ---------------------------------------------------------------------------
# Main DB creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any existing tables so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS unit_financials;
        DROP TABLE IF EXISTS business_units;
        DROP TABLE IF EXISTS yearly_financials;
        DROP TABLE IF EXISTS metric_aliases;
        DROP TABLE IF EXISTS financial_metrics;
        """
    )

    # Create schema
    cur.executescript(
        """
        CREATE TABLE financial_metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metric_aliases (
            alias TEXT PRIMARY KEY,
            metric_id INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES financial_metrics(id)
        );

        CREATE TABLE yearly_financials (
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY (metric_id) REFERENCES financial_metrics(id)
        );

        -- Noise tables
        CREATE TABLE business_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE unit_financials (
            business_unit_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (business_unit_id, metric_id, year),
            FOREIGN KEY (business_unit_id) REFERENCES business_units(id),
            FOREIGN KEY (metric_id) REFERENCES financial_metrics(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the *essential* metric and its aliases
    # ------------------------------------------------------------------
    canonical_metric = "carrying amount reported on the consolidated balance sheet"
    cur.execute("INSERT INTO financial_metrics (name) VALUES (?)", (canonical_metric,))
    carrying_metric_id = cur.lastrowid

    # Add a couple of plausible aliases that the agent might stumble upon
    aliases = [
        "carrying amount (balance sheet)",
        "balance sheet carrying amount",
    ]
    for alias in aliases:
        cur.execute(
            "INSERT INTO metric_aliases (alias, metric_id) VALUES (?, ?)", (alias, carrying_metric_id)
        )

    # Insert the two *critical* yearly values that drive the final answer
    rows: List[Tuple[int, int, int]] = [
        (carrying_metric_id, 2009, 3338),
        (carrying_metric_id, 2008, 4273),
    ]
    cur.executemany(
        "INSERT INTO yearly_financials (metric_id, year, amount_millions) VALUES (?,?,?)",
        rows,
    )

    # ------------------------------------------------------------------
    # Populate the database with plenty of distractor data
    # ------------------------------------------------------------------
    random_metric_ids = _insert_distractor_metrics(cur, n=20)
    _populate_yearly_values(cur, random_metric_ids, years=[2006, 2007, 2008, 2009, 2010])

    unit_ids = _create_business_units(cur, n_units=8)
    _populate_unit_financials(cur, unit_ids, [carrying_metric_id] + random_metric_ids, years=[2006, 2007, 2008, 2009, 2010])

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
