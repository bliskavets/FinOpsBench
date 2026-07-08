import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
Augmented synthetic database generator for the financial-compensation scenario.
The objective of this augmented schema is to complicate the retrieval path
for the key metric ("income tax benefit realized") by:
  • Normalising the data into multiple related tables (years, metrics, metric values).
  • Introducing alias mapping for metric names so that the canonical metric id
    has to be resolved through an indirection layer.
  • Adding a variety of additional (irrelevant) metrics and multiple years that
    are NOT required to answer the evaluation question, thus increasing the
    search space.
The ground-truth values used in evaluation remain the same as in the simple
schema:
  Year 2016 → 6.0
  Year 2017 → 3.0
  Year 2018 → 2.0
The database is still stored in a single SQLite file whose location is given
via --output (defaults to "synthetic_finance.db").
"""

###############################################################################
# DATA DEFINITIONS                                                            #
###############################################################################

# Canonical list of years we want in the database (includes extra noise years)
YEARS: List[int] = [2014, 2015, 2016, 2017, 2018, 2019, 2020]

# Metrics we place into the DB – first entry is the one that will be required
# for evaluation.  The rest are decoys.
METRICS: List[str] = [
    "income tax benefit realized",   # index 0 ⇒ evaluation metric
    "intrinsic value",
    "exercise proceeds",
    "expected volatility",
    "dividend yield",
    "risk-free interest rate",
]

# Aliases map for metrics – adds another hop.
ALIAS_MAP = {
    "income_tax_benefit_realized": "income tax benefit realized",
    "tax benefit": "income tax benefit realized",
    "intrinsic_value": "intrinsic value",
}

# Ground-truth values for income tax benefit realised (years → value)
TRUE_ITBR = {
    2016: 6.0,
    2017: 3.0,
    2018: 2.0,
}


def _random_metric_value(metric: str) -> float:
    """Return a pseudo-random but reproducible float for decoy metrics."""
    random.seed(hash(metric) & 0xFFFF_FFFF)
    return round(random.uniform(1.0, 25.0), 2)


###############################################################################
# DATABASE BUILD ROUTINE                                                      #
###############################################################################

def build_augmented_db(db_path: str):
    if os.path.isfile(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definitions
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL,
            notes   TEXT
        );

        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            unit        TEXT,
            category    TEXT
        );

        /* Junction table with metric values */
        CREATE TABLE metric_values (
            year_id     INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)  REFERENCES years(id)   ON DELETE CASCADE,
            FOREIGN KEY (metric_id) REFERENCES metrics(id) ON DELETE CASCADE
        );

        /* Optional indirection layer for aliases */
        CREATE TABLE metric_aliases (
            alias       TEXT PRIMARY KEY,
            metric_id   INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id) ON DELETE CASCADE
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate years and metrics tables
    # ---------------------------------------------------------------------
    cur.executemany("INSERT INTO years (year) VALUES (?)", [(y,) for y in YEARS])
    cur.executemany("INSERT INTO metrics (name) VALUES (?)", [(m,) for m in METRICS])

    # Resolve helper maps
    cur.execute("SELECT id, year FROM years")
    year_id_by_year = {year: idx for idx, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM metrics")
    metric_id_by_name = {name: idx for idx, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Populate metric values – include decoys
    # ---------------------------------------------------------------------
    records: List[Tuple[int, int, float]] = []
    for year in YEARS:
        for metric in METRICS:
            if metric == "income tax benefit realized" and year in TRUE_ITBR:
                value = TRUE_ITBR[year]
            else:
                value = _random_metric_value(metric + str(year))
            records.append((year_id_by_year[year], metric_id_by_name[metric], value))

    cur.executemany(
        "INSERT INTO metric_values (year_id, metric_id, value) VALUES (?, ?, ?)",
        records,
    )

    # ---------------------------------------------------------------------
    # Populate alias table – include multiple aliases for some metrics
    # ---------------------------------------------------------------------
    alias_rows = [
        (alias, metric_id_by_name[canonical]) for alias, canonical in ALIAS_MAP.items()
    ]
    cur.executemany(
        "INSERT INTO metric_aliases (alias, metric_id) VALUES (?, ?)", alias_rows
    )

    conn.commit()
    conn.close()


###############################################################################
# CLI ENTRY-POINT                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be created.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
