import argparse
import sqlite3
import os
from typing import Dict, Tuple, List

"""
Augmented Synthetic Database Generator for Liquidity-Related Metrics
-------------------------------------------------------------------
This generator creates a richer schema than the minimal version.  The
objective is to force an agent to reason through *multiple* relational
hops (entity ➜ metric ➜ period ➜ value) as well as to wade through
extraneous data that are *not* required for the final answer.

Schema
======
1. entities
   id   INTEGER  PK
   name TEXT     UNIQUE          -- e.g., "Citi", "BankAlpha"

2. metrics
   id   INTEGER  PK
   name TEXT     UNIQUE          -- e.g., "hqla_excess_net_outflows"

3. periods
   id            INTEGER  PK
   year          INTEGER          -- calendar year (2016, 2017 …)
   quarter       INTEGER          -- 1-4  (we use 4 for Dec-31 year-end)
   period_label  TEXT             -- human label such as "Dec 31 2017"

4. metric_values
   id         INTEGER  PK
   entity_id  INTEGER  FK → entities.id
   metric_id  INTEGER  FK → metrics.id
   period_id  INTEGER  FK → periods.id
   value      REAL                 -- *in billions of USD*
   unit       TEXT                 -- for completeness, always "billion_usd" here

Only a *subset* of the inserted rows are useful to compute the asked
percentage increase.  The rest exist purely as distractors.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE entities (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            quarter       INTEGER NOT NULL,
            period_label  TEXT    NOT NULL
        );

        CREATE TABLE metric_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id  INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            period_id  INTEGER NOT NULL,
            value      REAL    NOT NULL,
            unit       TEXT    NOT NULL,
            FOREIGN KEY(entity_id) REFERENCES entities(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id),
            FOREIGN KEY(period_id) REFERENCES periods(id)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, int]]:
    """Insert entities, metrics, periods and return mapping dictionaries."""

    # Entities --------------------------------------------------------------
    entities = ["Citi", "BankAlpha", "BankBeta"]
    cur.executemany("INSERT INTO entities(name) VALUES (?);", [(e,) for e in entities])
    cur.execute("SELECT id, name FROM entities;")
    ent_map = {row[1]: row[0] for row in cur.fetchall()}

    # Metrics ---------------------------------------------------------------
    metrics = [
        "hqla_excess_net_outflows",
        "hqla",
        "net_outflows",
        "lcr",
        "nsfr",
        "total_assets",   # noise metric
        "cfo_ratio"        # another noise metric
    ]
    cur.executemany("INSERT INTO metrics(name) VALUES (?);", [(m,) for m in metrics])
    cur.execute("SELECT id, name FROM metrics;")
    met_map = {row[1]: row[0] for row in cur.fetchall()}

    # Periods ---------------------------------------------------------------
    period_rows: List[Tuple[int, int, str]] = [  # year, quarter, label
        (2016, 4, "Dec 31 2016"),
        (2017, 3, "Sept 30 2017"),
        (2017, 4, "Dec 31 2017"),
        (2018, 4, "Dec 31 2018")   # extra noise
    ]
    cur.executemany(
        "INSERT INTO periods(year, quarter, period_label) VALUES (?, ?, ?);",
        period_rows,
    )
    cur.execute("SELECT id, year, quarter FROM periods;")
    per_map = {(row[1], row[2]): row[0] for row in cur.fetchall()}  # key => id

    return ent_map, met_map, per_map


def _insert_metric_values(cur: sqlite3.Cursor, ent_map, met_map, per_map):
    """Populate metric_values with both relevant and irrelevant rows."""

    rows = []

    # ---------------------------------------------------------------
    # Relevant values for Citi / hqla_excess_net_outflows
    # ---------------------------------------------------------------
    rows.extend([
        (ent_map["Citi"], met_map["hqla_excess_net_outflows"], per_map[(2016, 4)], 71.3, "billion_usd"),
        (ent_map["Citi"], met_map["hqla_excess_net_outflows"], per_map[(2017, 3)], 83.5, "billion_usd"),
        (ent_map["Citi"], met_map["hqla_excess_net_outflows"], per_map[(2017, 4)], 82.1, "billion_usd"),
    ])

    # ---------------------------------------------------------------
    # Additional genuine Citi metrics (distractors)
    # ---------------------------------------------------------------
    rows.extend([
        (ent_map["Citi"], met_map["hqla"],          per_map[(2016, 4)], 403.7, "billion_usd"),
        (ent_map["Citi"], met_map["hqla"],          per_map[(2017, 4)], 446.4, "billion_usd"),
        (ent_map["Citi"], met_map["net_outflows"],  per_map[(2016, 4)], 332.5, "billion_usd"),
        (ent_map["Citi"], met_map["net_outflows"],  per_map[(2017, 4)], 364.3, "billion_usd"),
        (ent_map["Citi"], met_map["lcr"],           per_map[(2017, 4)], 123.0, "percent"),
        (ent_map["Citi"], met_map["nsfr"],          per_map[(2017, 4)], 106.0, "percent"),
    ])

    # ---------------------------------------------------------------
    # Irrelevant data for competitor banks
    # ---------------------------------------------------------------
    import random

    def random_bil(low: float = 30, high: float = 150):
        return round(random.uniform(low, high), 1)

    for bank in ("BankAlpha", "BankBeta"):
        for year in (2016, 2017):
            # give them random values for the key metric (noise)
            rows.append((ent_map[bank], met_map["hqla_excess_net_outflows"], per_map[(year, 4)], random_bil(), "billion_usd"))
            # plus some other random metrics
            rows.append((ent_map[bank], met_map["total_assets"], per_map[(year, 4)], random_bil(200, 600), "billion_usd"))

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO metric_values (entity_id, metric_id, period_id, value, unit)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )

# ---------------------------------------------------------------------------
# Main build function
# ---------------------------------------------------------------------------

def build_database(path: str = DEFAULT_DB_PATH):
    # Start fresh for idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _ensure_tables(cur)
    ent_map, met_map, per_map = _insert_reference_data(cur)
    _insert_metric_values(cur, ent_map, met_map, per_map)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database with extra complexity.")
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_PATH,
        help="Destination path for the SQLite database (default: synthetic_finance.db)")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()