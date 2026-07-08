import argparse
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic database generator for the multifamily–housing scenario
--------------------------------------------------------------------------
Compared with the initial version, the augmented schema deliberately spreads
information across multiple tables and adds non-essential (distracting) rows
so that an agent has to perform additional reasoning steps to extract the
figures needed to answer the question:
    "What is the percentage of unconsolidated units among the total units?"

Schema overview
===============
1. ownership_categories
   --------------------
   id   INTEGER  PRIMARY KEY
   name TEXT     UNIQUE NOT NULL            -- e.g. "consolidated"

2. category_metrics
   ----------------
   category_id INTEGER   NOT NULL           -- FK → ownership_categories(id)
   metric      TEXT      NOT NULL           -- "units", "communities", etc.
   year        INTEGER   NOT NULL           -- e.g. 2018
   value       INTEGER   NOT NULL
   PRIMARY KEY (category_id, metric, year)

3. commercial_stats  (irrelevant to the target answer; adds noise)
   ----------------------------------------------------------------
   id          INTEGER PRIMARY KEY
   property    TEXT    NOT NULL
   year        INTEGER NOT NULL
   sq_ft       INTEGER NOT NULL

Only the first two tables are required to derive the correct answer, but the
third one exists to mislead naive strategies that enumerate all tables.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ownership_categories (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS category_metrics (
            category_id INTEGER  NOT NULL,
            metric      TEXT     NOT NULL,
            year        INTEGER  NOT NULL,
            value       INTEGER  NOT NULL,
            PRIMARY KEY (category_id, metric, year),
            FOREIGN KEY (category_id) REFERENCES ownership_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commercial_stats (
            id       INTEGER PRIMARY KEY,
            property TEXT    NOT NULL,
            year     INTEGER NOT NULL,
            sq_ft    INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def _insert_categories(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    categories = [
        (1, "consolidated"),
        (2, "unconsolidated"),
        (3, "joint venture"),   # noise
        (4, "affiliate"),       # noise
        (5, "total"),
    ]
    cur.executemany("INSERT OR IGNORE INTO ownership_categories(id, name) VALUES (?, ?);", categories)
    return categories


def _insert_category_metrics(cur: sqlite3.Cursor, categories: List[Tuple[int, str]]):
    # Helper to fetch ID by name
    name_to_id = {name: cid for cid, name in categories}

    # Core figures for 2018 (the year relevant to the question)
    data_2018 = [
        (name_to_id["consolidated"],   "communities", 2018, 303),
        (name_to_id["consolidated"],   "units",       2018, 100_595),
        (name_to_id["unconsolidated"], "communities", 2018, 1),
        (name_to_id["unconsolidated"], "units",       2018, 269),
        (name_to_id["total"],          "communities", 2018, 304),
        (name_to_id["total"],          "units",       2018, 100_864),
        # Irrelevant categories for 2018 (noise)
        (name_to_id["joint venture"],  "communities", 2018, 10),
        (name_to_id["joint venture"],  "units",       2018, 5_000),
        (name_to_id["affiliate"],      "communities", 2018, 3),
        (name_to_id["affiliate"],      "units",       2018, 1_500),
    ]

    # Additional years (noise) — include slight changes to demonstrate the
    # importance of choosing the correct year when querying.
    data_2019 = [
        (name_to_id["consolidated"],   "communities", 2019, 320),
        (name_to_id["consolidated"],   "units",       2019, 105_000),
        (name_to_id["unconsolidated"], "communities", 2019, 1),
        (name_to_id["unconsolidated"], "units",       2019, 300),
        (name_to_id["total"],          "communities", 2019, 321),
        (name_to_id["total"],          "units",       2019, 105_300),
        # Noise categories remain unchanged in 2019
        (name_to_id["joint venture"],  "communities", 2019, 11),
        (name_to_id["joint venture"],  "units",       2019, 5_200),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO category_metrics(category_id, metric, year, value) "
        "VALUES (?, ?, ?, ?);",
        data_2018 + data_2019,
    )


def _insert_commercial_stats(cur: sqlite3.Cursor):
    rows = [
        (1, "Retail Plaza A", 2018, 120_000),
        (2, "Office Block B", 2018, 140_000),
        (3, "Retail Plaza A", 2019, 125_000),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO commercial_stats(id, property, year, sq_ft) VALUES (?, ?, ?, ?);",
        rows,
    )


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    categories = _insert_categories(cur)
    _insert_category_metrics(cur, categories)
    _insert_commercial_stats(cur)
    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
