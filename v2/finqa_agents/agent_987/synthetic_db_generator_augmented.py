import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py

This generator creates a richer, more confusing SQLite database than the
original simple version.  The goal is to preserve the pieces of data needed to
compute the 2018 Debt-to-Equity ratio while surrounding them with plenty of
additional (distracting) information and a deeper schema that requires a
multi-hop retrieval path.

Schema (all amounts expressed in millions of USD):

1. asset_categories
   • id      INTEGER  PK
   • name    TEXT     (e.g. "Equity", "Debt", "Commodities", …)

2. risk_measures
   • id      INTEGER  PK
   • measure TEXT     (e.g. "10pct_decline", "99VaR", "Stress_Test")

3. market_risk_values
   • id               INTEGER  PK
   • category_id      INTEGER  FK → asset_categories(id)
   • year             INTEGER
   • risk_measure_id  INTEGER  FK → risk_measures(id)
   • amount_millions  REAL

Only the rows where (measure == "10pct_decline" AND year == 2018) for categories
"Debt" and "Equity" are relevant to the target question, but many additional
rows are inserted to increase the search space.
"""


###############################################################################
# Database creation helpers
###############################################################################

def _create_schema(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS market_risk_values;
        DROP TABLE IF EXISTS asset_categories;
        DROP TABLE IF EXISTS risk_measures;

        CREATE TABLE asset_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE risk_measures (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            measure TEXT UNIQUE NOT NULL
        );

        CREATE TABLE market_risk_values (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id      INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            risk_measure_id  INTEGER NOT NULL,
            amount_millions  REAL    NOT NULL,
            FOREIGN KEY(category_id)     REFERENCES asset_categories(id),
            FOREIGN KEY(risk_measure_id) REFERENCES risk_measures(id)
        );
        """
    )


def _populate_lookup_tables(cur):
    categories = [
        "Equity",
        "Debt",
        "Total",
        "Commodities",
        "FX",
        "Rates",
    ]
    cur.executemany("INSERT INTO asset_categories(name) VALUES (?)", [(c,) for c in categories])

    measures = [
        "10pct_decline",  # the one that matters
        "99VaR",
        "Stress_Test",
    ]
    cur.executemany("INSERT INTO risk_measures(measure) VALUES (?)", [(m,) for m in measures])

    # Build simple in-memory maps (name → id) for convenience
    cur.execute("SELECT id, name FROM asset_categories")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, measure FROM risk_measures")
    meas_map = {name: mid for mid, name in cur.fetchall()}

    return cat_map, meas_map


def _insert_core_rows(cur, cat_map, meas_map):
    """Insert the ground-truth rows that the evaluation depends on."""
    core_rows = [
        # 2018 values
        (cat_map["Equity"], 2018, meas_map["10pct_decline"], 1923.0),
        (cat_map["Debt"],   2018, meas_map["10pct_decline"], 1890.0),
        (cat_map["Total"],  2018, meas_map["10pct_decline"], 3813.0),
        # Historical comparison values (2017)
        (cat_map["Equity"], 2017, meas_map["10pct_decline"], 2096.0),
        (cat_map["Debt"],   2017, meas_map["10pct_decline"], 1606.0),
        (cat_map["Total"],  2017, meas_map["10pct_decline"], 3702.0),
    ]
    cur.executemany(
        """
        INSERT INTO market_risk_values
              (category_id, year, risk_measure_id, amount_millions)
        VALUES (?, ?, ?, ?)
        """,
        core_rows,
    )


def _insert_distractor_rows(cur, cat_map, meas_map):
    """Fill the DB with plenty of plausible but irrelevant data."""
    random.seed(42)  # deterministic but non-obvious noise

    years = [2016, 2017, 2018, 2019, 2020]
    categories = list(cat_map.keys())
    measures = list(meas_map.keys())

    bulk_rows = []

    for yr in years:
        for cat in categories:
            for meas in measures:
                # Avoid duplicating the rows that were already inserted for the
                # 10pct_decline measure in 2017/2018 for Equity/Debt/Total.
                if (
                    meas == "10pct_decline"
                    and yr in {2017, 2018}
                    and cat in {"Equity", "Debt", "Total"}
                ):
                    continue

                # Generate a random but realistic amount
                amount = round(random.uniform(400.0, 6000.0), 2)
                bulk_rows.append((cat_map[cat], yr, meas_map[meas], amount))

    cur.executemany(
        """
        INSERT INTO market_risk_values
              (category_id, year, risk_measure_id, amount_millions)
        VALUES (?, ?, ?, ?)
        """,
        bulk_rows,
    )


def create_database(path: str):
    """Create a fresh augmented SQLite DB at *path*."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    cat_map, meas_map = _populate_lookup_tables(cur)
    _insert_core_rows(cur, cat_map, meas_map)
    _insert_distractor_rows(cur, cat_map, meas_map)

    conn.commit()
    conn.close()


###############################################################################
# CLI entry point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic_finance.db with a richer schema and distractor data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
