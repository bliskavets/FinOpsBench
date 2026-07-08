import argparse
import os
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py

This script creates a more elaborate SQLite database than the one used in the
base environment.  The goal is to preserve the data required to compute the
question’s answer while surrounding it with additional (irrelevant) data and a
more fragmented schema so that agents have to follow a slightly longer path to
uncover the necessary numbers.

Schema (overview)
-----------------
1. entities                – master table for companies, indices, etc.
2. entity_aliases          – alternative spellings / tickers.
3. return_series           – high-level metadata for each return series.
4. return_observations     – the actual numeric values.
5. sectors                 – totally irrelevant for the target question but a
                              realistic distraction.

Only tables 1, 3 and 4 are strictly necessary for the computation, but the
presence of the others makes the DB look more realistic and increases the
surface area for the agent.
"""

###############################################################################
# Helper functions
###############################################################################

def _safe_remove(path: str):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE entities (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            entity_type TEXT CHECK (entity_type IN ('company','index')) NOT NULL
        );

        CREATE TABLE entity_aliases (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id  INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
            alias      TEXT NOT NULL
        );

        /* Metadata about a given return series (e.g., cumulative, total return, etc.) */
        CREATE TABLE return_series (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id       INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
            series_name     TEXT NOT NULL,  -- e.g. '5y_cumulative_total_return'
            currency        TEXT NOT NULL DEFAULT 'USD'
        );

        /* The actual numbers. */
        CREATE TABLE return_observations (
            series_id   INTEGER NOT NULL REFERENCES return_series(id) ON DELETE CASCADE,
            year        INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (series_id, year)
        );

        /* Irrelevant distraction table – sectors for companies. */
        CREATE TABLE sectors (
            entity_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
            sector     TEXT,
            PRIMARY KEY (entity_id)
        );
        """
    )


def _insert_entities(cur: sqlite3.Cursor):
    # Core entities that matter
    entities_core = [
        ("Edwards Lifesciences Corporation", "company"),
        ("S&P 500", "index"),
        ("S&P 500 Healthcare Equipment Index", "index"),
    ]

    # A handful of distractor entities (will get random data)
    distractors = [
        ("ACME Industrial", "company"),
        ("Globex Corporation", "company"),
        ("FooBar Medical Index", "index"),
        ("Russell 3000", "index"),
    ]

    cur.executemany("INSERT INTO entities (name, entity_type) VALUES (?,?);", entities_core + distractors)

    # Aliases for the main ones
    alias_rows = []
    for name, _ in entities_core:
        cur.execute("SELECT id FROM entities WHERE name = ?;", (name,))
        entity_id = cur.fetchone()[0]
        if "Edwards" in name:
            alias_rows.extend([
                (entity_id, "Edwards Lifesciences"),
                (entity_id, "EW"),
            ])
        elif name == "S&P 500":
            alias_rows.extend([
                (entity_id, "Standard & Poor 500"),
                (entity_id, "S and P 500"),
            ])
        elif "Healthcare" in name:
            alias_rows.append((entity_id, "S&P 500 Health Equip"))

    cur.executemany("INSERT INTO entity_aliases (entity_id, alias) VALUES (?,?);", alias_rows)

    # Toss every company into a random sector (pure distraction)
    sectors = [
        "Healthcare", "Industrials", "Technology", "Utilities", "Consumer Discretionary",
    ]
    cur.execute("SELECT id, entity_type FROM entities;")
    for ent_id, ent_type in cur.fetchall():
        if ent_type == "company":
            sector = random.choice(sectors)
            cur.execute("INSERT INTO sectors (entity_id, sector) VALUES (?,?);", (ent_id, sector))


def _insert_return_series(cur: sqlite3.Cursor):
    # Helper to create a series and observations
    def add_series(entity_name: str, yearly_values: dict):
        cur.execute("SELECT id FROM entities WHERE name = ?;", (entity_name,))
        entity_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO return_series (entity_id, series_name, currency) VALUES (?,?,?);",
            (entity_id, "5y_cumulative_total_return", "USD"),
        )
        series_id = cur.lastrowid
        # Insert per-year observations
        for yr, val in yearly_values.items():
            cur.execute(
                "INSERT INTO return_observations (series_id, year, value) VALUES (?,?,?);",
                (series_id, yr, val),
            )

    # Data for the three core entities (values mirror original task)
    add_series(
        "Edwards Lifesciences Corporation",
        {
            2010: 186.16,
            2011: 162.81,
            2012: 207.65,
            2013: 151.43,
            2014: 293.33,
        },
    )
    add_series(
        "S&P 500",
        {2010: 115.06, 2011: 117.49, 2012: 136.30, 2013: 180.44, 2014: 205.14},
    )
    add_series(
        "S&P 500 Healthcare Equipment Index",
        {2010: 96.84, 2011: 102.07, 2012: 120.66, 2013: 153.85, 2014: 194.33},
    )

    # Inject distractor numeric data – random plausible values for each extra entity
    cur.execute(
        """SELECT name FROM entities WHERE name NOT IN (
            'Edwards Lifesciences Corporation', 'S&P 500', 'S&P 500 Healthcare Equipment Index'
        );"""
    )
    for (name,) in cur.fetchall():
        values = {yr: round(random.uniform(80, 320), 2) for yr in range(2010, 2015)}
        add_series(name, values)


def build_database(db_path: str):
    _safe_remove(db_path)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Schema
    _create_schema(cur)

    # 2) Data
    _insert_entities(cur)
    _insert_return_series(cur)

    conn.commit()
    conn.close()


###############################################################################
# Entry-point
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")