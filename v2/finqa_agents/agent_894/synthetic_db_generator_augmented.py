import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Synthetic Database Generator  – AUGMENTED VERSION
# -----------------------------------------------------------------------------
# Compared with the minimal database, this version normalises the schema and
# sprinkles in additional, distracting data so that an agent must follow a more
# involved reasoning chain to obtain the correct answer.
#
# Schema Overview
#  1. company
#       id      INTEGER  PRIMARY KEY
#       name    TEXT     UNIQUE NOT NULL
#
#  2. fuel_type
#       id      INTEGER  PRIMARY KEY
#       name    TEXT     UNIQUE NOT NULL   -- examples: nuclear, gas/oil …
#
#  3. capability
#       company_id   INTEGER   NOT NULL  REFERENCES company(id)
#       fuel_type_id INTEGER   NOT NULL  REFERENCES fuel_type(id)
#       mw           REAL      NOT NULL  -- dependable load-carrying capability
#       PRIMARY KEY (company_id, fuel_type_id)
#
#  4. franchise  (IRRELEVANT distraction table)
#       company_id   INTEGER   NOT NULL  REFERENCES company(id)
#       region       TEXT      NOT NULL
#       years        INTEGER   NOT NULL  -- term length
#
#  5. load_projection (IRRELEVANT distraction table)
#       company_id   INTEGER   NOT NULL  REFERENCES company(id)
#       year         INTEGER   NOT NULL
#       summer_peak_mw REAL    NOT NULL
#
# The target information (generation capability) is fragmented across company →
# capability → fuel_type, forcing multi-hop joins.
# -----------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# Core data from the original scenario (MW values)
BASE_CAPABILITY = {
    "entergy arkansas":     {"total": 4774, "nuclear": 1823, "gas/oil": 1668, "coal": 1209, "hydro": 74},
    "entergy gulf states louisiana": {"total": 3317, "nuclear": 974, "gas/oil": 1980, "coal": 363},
    "entergy louisiana":    {"total": 5424, "nuclear": 1159, "gas/oil": 4265},
    "entergy mississippi":  {"total": 3229, "nuclear": 0, "gas/oil": 2809, "coal": 420},
    "entergy new orleans":  {"total": 764,  "nuclear": 0, "gas/oil": 764},
    "entergy texas":        {"total": 2538, "nuclear": 0, "gas/oil": 2269, "coal": 269},
    "system energy":        {"total": 1071, "nuclear": 1071},
}

# Additional, non-essential companies to increase noise
EXTRA_COMPANIES = {
    "duke energy":          {"total": 8000, "nuclear": 2400, "gas/oil": 3000, "coal": 2600},
    "southern co":          {"total": 10000, "nuclear": 2000, "gas/oil": 5000, "coal": 3000},
}

FUEL_TYPES = [
    "nuclear",
    "gas/oil",
    "coal",
    "hydro",
    "solar",
    "wind",
]

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _insert_many(cursor, sql: str, rows: List[Tuple]):
    """Utility wrapper around executemany."""
    cursor.executemany(sql, rows)


def _prepare_company_rows():
    """Combine core and extra companies into a single iterable of names."""
    names = list(BASE_CAPABILITY.keys()) + list(EXTRA_COMPANIES.keys())
    return [(idx + 1, name) for idx, name in enumerate(names)]


def _prepare_fuel_type_rows():
    return [(idx + 1, name) for idx, name in enumerate(FUEL_TYPES)]


def _lookup_id(mapping: List[Tuple[int, str]], target: str) -> int:
    for _id, name in mapping:
        if name == target:
            return _id
    raise KeyError(target)


def build_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop existing schema (idempotency)
        cur.executescript(
            """
            PRAGMA foreign_keys = OFF;
            DROP TABLE IF EXISTS capability;
            DROP TABLE IF EXISTS franchise;
            DROP TABLE IF EXISTS load_projection;
            DROP TABLE IF EXISTS company;
            DROP TABLE IF EXISTS fuel_type;
            PRAGMA foreign_keys = ON;
            """
        )

        # Create tables
        cur.execute(
            """
            CREATE TABLE company (
                id   INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE fuel_type (
                id   INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE capability (
                company_id   INTEGER NOT NULL,
                fuel_type_id INTEGER NOT NULL,
                mw           REAL    NOT NULL,
                PRIMARY KEY (company_id, fuel_type_id),
                FOREIGN KEY (company_id)   REFERENCES company(id),
                FOREIGN KEY (fuel_type_id) REFERENCES fuel_type(id)
            )
            """
        )

        # Irrelevant tables for noise
        cur.execute(
            """
            CREATE TABLE franchise (
                company_id INTEGER NOT NULL,
                region     TEXT    NOT NULL,
                years      INTEGER NOT NULL,
                FOREIGN KEY (company_id) REFERENCES company(id)
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE load_projection (
                company_id      INTEGER NOT NULL,
                year            INTEGER NOT NULL,
                summer_peak_mw  REAL    NOT NULL,
                FOREIGN KEY (company_id) REFERENCES company(id)
            )
            """
        )

        # Populate the dimension tables
        company_rows = _prepare_company_rows()
        fuel_rows = _prepare_fuel_type_rows()
        _insert_many(cur, "INSERT INTO company(id, name) VALUES (?, ?)", company_rows)
        _insert_many(cur, "INSERT INTO fuel_type(id, name) VALUES (?, ?)", fuel_rows)

        # Build a dict for quick id lookup
        company_id_map = {name: cid for cid, name in company_rows}
        fuel_id_map = {name: fid for fid, name in fuel_rows}

        # Helper to explode capability dictionary into rows
        def capability_rows(source_dict):
            for comp_name, fuels in source_dict.items():
                cid = company_id_map[comp_name]
                for f_name, mw in fuels.items():
                    if f_name == "total":
                        continue  # totals not stored at fuel granularity
                    # If a fuel type isn't pre-defined (e.g., solar for Entergy)
                    if f_name not in fuel_id_map:
                        continue
                    fid = fuel_id_map[f_name]
                    yield (cid, fid, float(mw))

        # Insert capability data (core + extras)
        rows_cap = list(capability_rows(BASE_CAPABILITY)) + list(capability_rows(EXTRA_COMPANIES))
        _insert_many(cur, "INSERT INTO capability(company_id, fuel_type_id, mw) VALUES (?, ?, ?)", rows_cap)

        # ------------------------------------------------------------------
        # Populate irrelevant tables with synthetic noise -------------------
        # ------------------------------------------------------------------
        franchise_rows = []
        load_rows = []
        regions = ["north", "south", "east", "west", "central"]
        for cid, name in company_rows:
            # Each company gets between 1-3 random franchises
            for _ in range(random.randint(1, 3)):
                franchise_rows.append((cid, random.choice(regions), random.choice([25, 30, 40, 50])))
            # Load projections for 3 sample years
            base_peak = random.uniform(1500, 5000)
            for year in (2023, 2024, 2025):
                # random fluctuation ±5%
                fluct = base_peak * random.uniform(-0.05, 0.05)
                load_rows.append((cid, year, base_peak + fluct))

        _insert_many(cur, "INSERT INTO franchise(company_id, region, years) VALUES (?, ?, ?)", franchise_rows)
        _insert_many(cur, "INSERT INTO load_projection(company_id, year, summer_peak_mw) VALUES (?, ?, ?)", load_rows)

        conn.commit()

# -----------------------------------------------------------------------------
# CLI entrypoint
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer schema.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Target SQLite DB path (default: synthetic_finance.db)")
    args = parser.parse_args()
    build_database(Path(args.output))


if __name__ == "__main__":
    main()
