import argparse
import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic Database Generator (Augmented Version)
# ---------------------------------------------------------------------------
# This script builds a richer schema than the minimal one used in the initial
# environment.  It introduces the concept of multiple pension / benefit plans
# and normalises the "asset class" dimension into its own lookup table.  This
# allows the true information path to require (at inference time) at least two
# joins:
#   plans -> plan_yearly_assets -> asset_classes
# Noise records are also inserted so that an agent has to be precise when
# formulating queries.
# ---------------------------------------------------------------------------

def get_connection(path: str) -> sqlite3.Connection:
    """Create a connection to the SQLite DB at *path* (creating the file if
    necessary).  `detect_types` allows automatic type conversions when the DB
    is later queried by the tool layer.
    """
    return sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)


def init_schema(conn: sqlite3.Connection) -> None:
    """Create all tables required for the augmented synthetic environment."""
    cur = conn.cursor()

    # Lookup table for plans.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id       INTEGER PRIMARY KEY,
            plan_name     TEXT NOT NULL UNIQUE
        );
        """
    )

    # Lookup table for asset classes.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_classes (
            asset_class_id INTEGER PRIMARY KEY,
            asset_name     TEXT NOT NULL UNIQUE,
            category       TEXT           -- e.g. "equity", "debt", etc.
        );
        """
    )

    # Facts table – percentage allocation per plan/year/asset-class.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_yearly_assets (
            plan_id         INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            asset_class_id  INTEGER NOT NULL,
            percent         REAL    NOT NULL,
            PRIMARY KEY (plan_id, year, asset_class_id),
            FOREIGN KEY (plan_id)        REFERENCES plans(plan_id),
            FOREIGN KEY (asset_class_id) REFERENCES asset_classes(asset_class_id)
        );
        """
    )

    # A completely irrelevant table to add distraction.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_indices (
            index_symbol TEXT PRIMARY KEY,
            index_name   TEXT,
            closing_level REAL,
            record_date   DATE
        );
        """
    )

    conn.commit()


def _insert_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    cur.executemany(sql, rows)


def seed_data(conn: sqlite3.Connection) -> None:
    """Populate the augmented schema with both useful and distracting data."""
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1) Plans lookup
    # ---------------------------------------------------------------------
    plan_rows = [
        (1, "Qualified Defined-Benefit Pension Plan"),  # the relevant plan
        (2, "Supplementary Executive Retirement Plan"), # noise
        (3, "Postretirement Health Care Plan"),         # noise
    ]
    _insert_many(cur, "INSERT OR REPLACE INTO plans (plan_id, plan_name) VALUES (?, ?);", plan_rows)

    # ---------------------------------------------------------------------
    # 2) Asset classes lookup
    # ---------------------------------------------------------------------
    asset_rows = [
        (1, "equity securities", "equity"),
        (2, "debt securities",   "debt"),
        (3, "other",             "misc"),
        # A few extra irrelevant asset classes
        (4, "real estate",       "alternative"),
        (5, "commodities",       "alternative"),
    ]
    _insert_many(cur, "INSERT OR REPLACE INTO asset_classes (asset_class_id, asset_name, category) VALUES (?, ?, ?);", asset_rows)

    # Helper maps for convenience when building the fact rows
    plan_id_by_name = {name: pid for pid, name in [(row[0], row[1]) for row in plan_rows]}
    asset_id_by_name = {name: aid for aid, name, _ in asset_rows}

    # ---------------------------------------------------------------------
    # 3) Facts – allocations.  We include multiple years and multiple plans to
    #    increase noise.  Only the combination (plan_id=1, asset_class="debt
    #    securities", years 2017 & 2018) is needed to derive the answer.
    # ---------------------------------------------------------------------
    facts = []

    # Relevant plan (ID=1) true data
    facts.extend([
        (1, 2018, asset_id_by_name["equity securities"], 34.0),
        (1, 2018, asset_id_by_name["debt securities"],   49.0),
        (1, 2018, asset_id_by_name["other"],             17.0),

        (1, 2017, asset_id_by_name["equity securities"], 55.0),
        (1, 2017, asset_id_by_name["debt securities"],   28.0),
        (1, 2017, asset_id_by_name["other"],             17.0),
    ])

    # Add extra years for the relevant plan (noise)
    facts.extend([
        (1, 2016, asset_id_by_name["equity securities"], 60.0),
        (1, 2016, asset_id_by_name["debt securities"],   25.0),
        (1, 2016, asset_id_by_name["other"],             15.0),
    ])

    # Completely different plan allocations (noise)
    facts.extend([
        (2, 2018, asset_id_by_name["equity securities"], 70.0),
        (2, 2018, asset_id_by_name["debt securities"],   20.0),
        (2, 2018, asset_id_by_name["other"],             10.0),

        (2, 2017, asset_id_by_name["equity securities"], 68.0),
        (2, 2017, asset_id_by_name["debt securities"],   22.0),
        (2, 2017, asset_id_by_name["other"],             10.0),
    ])

    # Another noisy plan with a different set of asset classes
    facts.extend([
        (3, 2018, asset_id_by_name["real estate"], 40.0),
        (3, 2018, asset_id_by_name["commodities"], 60.0),

        (3, 2017, asset_id_by_name["real estate"], 45.0),
        (3, 2017, asset_id_by_name["commodities"], 55.0),
    ])

    _insert_many(cur,
                 "INSERT OR REPLACE INTO plan_yearly_assets (plan_id, year, asset_class_id, percent) VALUES (?, ?, ?, ?);",
                 facts)

    # ---------------------------------------------------------------------
    # 4) Irrelevant market index data – just noise so that direct DB inspection
    #    is more confusing.
    # ---------------------------------------------------------------------
    market_rows = [
        ("SPX", "S&P 500 Index", 2500.23, "2018-12-31"),
        ("DJI", "Dow Jones Industrial Average", 23000.50, "2018-12-31"),
    ]
    _insert_many(cur, "INSERT OR REPLACE INTO market_indices (index_symbol, index_name, closing_level, record_date) VALUES (?, ?, ?, ?);", market_rows)

    conn.commit()


def build_database(output_path: str):
    # Ensure parent directory exists so that SQLite can create the file.
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = get_connection(output_path)
    try:
        init_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    build_database(args.output)