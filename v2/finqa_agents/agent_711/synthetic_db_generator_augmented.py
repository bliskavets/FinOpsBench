"""synthetic_db_generator_augmented.py
-------------------------------------------------
Creates a richer / harder SQLite database than the
minimal version.  The core information required to
answer the target question is still present, but it
is now buried inside a more elaborate schema that
includes multiple components, lookup tables, and
several years of figures.  Extraneous tables that
look tempting but are ultimately irrelevant are also
created so that an agent which simply lists all
tables and picks one at random is likely to waste
reasoning steps.

Schema (augmented version)
==========================
1) ci_components
      id            INTEGER PRIMARY KEY
      name          TEXT    UNIQUE          -- e.g. "other_unrealized_comprehensive_income"
      display_name  TEXT                    -- human-readable label
      category      TEXT                    -- grouping meta-data (irrelevant to answer)

2) ci_component_aliases                -- adds an additional hop: name → id
      alias         TEXT PRIMARY KEY
      component_id  INTEGER  REFERENCES ci_components(id)

3) ci_balances                          -- fact table containing the numbers
      component_id  INTEGER
      fiscal_year   INTEGER
      balance       INTEGER              -- dollar amount in millions
      PRIMARY KEY (component_id, fiscal_year)
      FOREIGN KEY(component_id) REFERENCES ci_components(id)

4) financial_metrics (red-herring table)
      metric        TEXT
      fiscal_year   INTEGER
      value         REAL
      PRIMARY KEY (metric, fiscal_year)

Only tables (1)–(3) are necessary for the task, but (4) is included to
increase the search space.
"""

from __future__ import annotations

import argparse
import os
import random
import sqlite3
from typing import List, Tuple

###############################################################################
# Helper functions                                                            #
###############################################################################

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Tiny helper that wraps executemany with clearer typing."""
    cur.executemany(sql, rows)

###############################################################################
# Database creation                                                           #
###############################################################################

def create_augmented_database(db_path: str, seed: int = 42):
    """Create the augmented SQLite database.

    Parameters
    ----------
    db_path : str
        File path where the SQLite DB will be written.
    seed : int, optional
        Random seed so that dummy / red-herring numbers are reproducible.
    """
    # Start fresh each time the script is run
    if os.path.exists(db_path):
        os.remove(db_path)

    rng = random.Random(seed)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1) Core tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE ci_components (
            id           INTEGER PRIMARY KEY,
            name         TEXT UNIQUE,
            display_name TEXT,
            category     TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE ci_component_aliases (
            alias         TEXT PRIMARY KEY,
            component_id  INTEGER,
            FOREIGN KEY(component_id) REFERENCES ci_components(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE ci_balances (
            component_id INTEGER,
            fiscal_year  INTEGER,
            balance      INTEGER,
            PRIMARY KEY (component_id, fiscal_year),
            FOREIGN KEY(component_id) REFERENCES ci_components(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2) Red-herring / noise table
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            metric       TEXT,
            fiscal_year  INTEGER,
            value        REAL,
            PRIMARY KEY(metric, fiscal_year)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert component master data
    # ---------------------------------------------------------------------
    components = [
        (1, "unrealized_gain_on_available_for_sale_securities", "AFS Securities Gain/Loss", "OCI"),
        (2, "foreign_currency_translation", "FX Translation", "OCI"),
        (3, "other_unrealized_comprehensive_income", "Other Unrealized CI", "OCI"),
        (4, "other", "Miscellaneous", "OCI"),
    ]
    _exec_many(cur, "INSERT INTO ci_components VALUES (?,?,?,?);", components)

    # Aliases add an extra indirection layer
    aliases = [
        ("afs_securities", 1),
        ("fx_translation", 2),
        ("other_uci", 3),   # alias that tools will purposely use
        ("miscellaneous", 4),
    ]
    _exec_many(cur, "INSERT INTO ci_component_aliases VALUES (?,?);", aliases)

    # ---------------------------------------------------------------------
    # Insert balance figures — real numbers for component 3 (years 2000 & 2001)
    # plus a bunch of decoys to make the table large.
    # ---------------------------------------------------------------------
    real_balances = [
        # component_id, fiscal_year, balance (in millions)
        (3, 1999, 10),
        (3, 2000, -1),   # key value
        (3, 2001, 70),   # key value
        (3, 2002, 55),
        (3, 2003, 60),
    ]

    # Generate random balances for other components & years to clutter things
    decoy_balances: List[Tuple[int, int, int]] = []
    years = list(range(1998, 2004))
    for comp_id in [1, 2, 4]:
        for yr in years:
            decoy_balances.append((comp_id, yr, rng.randint(-100, 150)))

    _exec_many(cur, "INSERT INTO ci_balances VALUES (?,?,?);", real_balances + decoy_balances)

    # ---------------------------------------------------------------------
    # Populate red-herring financial metrics with random data
    # ---------------------------------------------------------------------
    metrics = ["tier1_capital_ratio", "return_on_equity", "net_interest_margin"]
    metric_rows = [
        (metric, yr, round(rng.uniform(3.0, 25.0), 2))
        for metric in metrics
        for yr in years
    ]
    _exec_many(cur, "INSERT INTO financial_metrics VALUES (?,?,?);", metric_rows)

    conn.commit()
    conn.close()

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
