import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
------------------------------------------------------------
Builds an augmented (and more distracting) SQLite database for
agent-based question answering.  The schema is purposely expanded so
that an agent must navigate multiple tables and ignore irrelevant
information in order to compute the average vested performance share
units for 2011-2013.

Schema overview
---------------
1. award_category
      id   INTEGER  PRIMARY KEY
      name TEXT     UNIQUE NOT NULL              e.g. "performance"

2. fiscal_year
      id   INTEGER  PRIMARY KEY
      year INTEGER  UNIQUE NOT NULL              e.g. 2012

3. vested_unit
      id               INTEGER  PRIMARY KEY
      award_category_id INTEGER  REFERENCES award_category(id)
      fiscal_year_id    INTEGER  REFERENCES fiscal_year(id)
      units             INTEGER  NOT NULL        vested units

4. payout_unit (decoy table ‑ NOT needed for the answer)
      id               INTEGER  PRIMARY KEY
      award_category_id INTEGER
      fiscal_year_id    INTEGER
      units             INTEGER                  payouts executed

Only the combination (award_category.name == "performance" AND
fiscal_year.year IN (2011, 2012, 2013)) is relevant to the target
question, but additional rows are inserted to increase complexity.
------------------------------------------------------------
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_dir(path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _exec_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    if rows:
        cur.executemany(stmt, rows)


# ---------------------------------------------------------------------------
# Core builder
# ---------------------------------------------------------------------------

def build_augmented_db(path: str = DEFAULT_DB_PATH):
    _ensure_dir(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS payout_unit;
        DROP TABLE IF EXISTS vested_unit;
        DROP TABLE IF EXISTS fiscal_year;
        DROP TABLE IF EXISTS award_category;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE award_category (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fiscal_year (
            id   INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE vested_unit (
            id               INTEGER PRIMARY KEY,
            award_category_id INTEGER NOT NULL,
            fiscal_year_id    INTEGER NOT NULL,
            units             INTEGER NOT NULL,
            FOREIGN KEY (award_category_id) REFERENCES award_category(id),
            FOREIGN KEY (fiscal_year_id)    REFERENCES fiscal_year(id)
        );

        -- Decoy / distraction table
        CREATE TABLE payout_unit (
            id               INTEGER PRIMARY KEY,
            award_category_id INTEGER NOT NULL,
            fiscal_year_id    INTEGER NOT NULL,
            units             INTEGER NOT NULL,
            FOREIGN KEY (award_category_id) REFERENCES award_category(id),
            FOREIGN KEY (fiscal_year_id)    REFERENCES fiscal_year(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    categories = [
        (1, "performance"),
        (2, "rsu"),
        (3, "sar"),
        (4, "option"),
    ]
    _exec_many(cur, "INSERT INTO award_category (id, name) VALUES (?, ?)", categories)

    years = [(idx + 1, yr) for idx, yr in enumerate(range(2009, 2016))]
    _exec_many(cur, "INSERT INTO fiscal_year (id, year) VALUES (?, ?)", years)

    # Helper: map actual values back to surrogate PK ids
    cat_id = {name: cid for cid, name in categories}
    year_id = {yr: fid for fid, yr in years}

    # ------------------------------------------------------------------
    # Populate vested_unit – include both relevant and irrelevant rows
    # ------------------------------------------------------------------
    vested_rows = []

    # 1) Performance category – REAL figures (relevant)
    perf_data = {
        2009: 45000,
        2010: 98000,
        2011: 54208,   # relevant
        2012: 213000,  # relevant
        2013: 148000,  # relevant
        2014: 160000,
        2015: 175000,
    }
    vested_rows.extend(
        (
            None,  # auto-id
            cat_id["performance"],
            year_id[yr],
            units,
        )
        for yr, units in perf_data.items()
    )

    # 2) RSU category – distraction figures
    rsu_data = {yr: (50000 + (yr - 2009) * 3000) for yr in range(2009, 2016)}
    vested_rows.extend(
        (None, cat_id["rsu"], year_id[yr], units) for yr, units in rsu_data.items()
    )

    # 3) SAR category – distraction figures
    sar_data = {yr: (30000 + (yr - 2009) * 2500) for yr in range(2009, 2016)}
    vested_rows.extend(
        (None, cat_id["sar"], year_id[yr], units) for yr, units in sar_data.items()
    )

    # 4) Option category – distraction figures
    option_data = {yr: (60000 + (yr - 2009) * 4000) for yr in range(2009, 2016)}
    vested_rows.extend(
        (None, cat_id["option"], year_id[yr], units) for yr, units in option_data.items()
    )

    _exec_many(
        cur,
        "INSERT INTO vested_unit (id, award_category_id, fiscal_year_id, units) VALUES (?, ?, ?, ?)",
        vested_rows,
    )

    # ------------------------------------------------------------------
    # Populate payout_unit with random-looking but irrelevant data
    # ------------------------------------------------------------------
    payout_rows = [
        (None, cat_id["performance"], year_id[2012], 213459),
        (None, cat_id["performance"], year_id[2013], 53990),
        (None, cat_id["rsu"],         year_id[2011], 12000),
        (None, cat_id["sar"],         year_id[2014], 15000),
    ]
    _exec_many(
        cur,
        "INSERT INTO payout_unit (id, award_category_id, fiscal_year_id, units) VALUES (?, ?, ?, ?)",
        payout_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
