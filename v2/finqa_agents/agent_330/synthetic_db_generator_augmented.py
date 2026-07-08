import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Creates a richer SQLite database than the minimal one used in the first
iteration.  The schema is deliberately expanded so that an agent has to
traverse a slightly longer (multi-hop) path to obtain the effective tax
rate for a given year.

Schema
------
1. tax_components
      id          INTEGER PRIMARY KEY AUTOINCREMENT
      year        INTEGER               -- calendar year (e.g. 2003)
      component   TEXT                  -- component label (e.g. "statutory")
      pct_value   REAL                  -- numeric percentage (e.g. 35.0)

   Each component is stored as a separate row.  The effective tax rate is
   **not** stored directly – it must be reconstructed by summing the
   year’s individual components.  (This will be encapsulated in a helper
   tool in the next step.)

2. tax_adjustments   (pure distraction for the agent)
      id          INTEGER PRIMARY KEY AUTOINCREMENT
      year        INTEGER
      adj_code    TEXT            -- arbitrary adjustment code
      description TEXT            -- free-text explanation
      pct_impact  REAL            -- impact in percentage points (can be 0)

   This table has no influence on the final answer but looks plausible
   enough to entice a non-robust agent to query it.

Only a subset of years (1999-2005) are populated.  The values for 2001-
2003 replicate the figures from the scenario so that the correct answer
remains –5.5%.
"""

###############################################################################
# Helper functions
###############################################################################

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_components (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year       INTEGER NOT NULL,
            component  TEXT NOT NULL,
            pct_value  REAL NOT NULL,
            UNIQUE(year, component)
        );
        """
    )

    # A decoy table – not required for the real computation.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            adj_code    TEXT NOT NULL,
            description TEXT,
            pct_impact  REAL DEFAULT 0.0
        );
        """
    )


def _insert_tax_components(cur: sqlite3.Cursor) -> None:
    # Base data for 2001-2003 (sourced from the original scenario):
    canonical_rows: List[Tuple[int, str, float]] = [
        # year, component, value
        # ---------- 2001 ----------
        (2001, "statutory", 35.0),
        (2001, "foreign_ops", -0.7),
        (2001, "state_local", 3.0),
        (2001, "other_federal", -0.2),
        # ---------- 2002 ----------
        (2002, "statutory", 35.0),
        (2002, "foreign_ops", 5.6),
        (2002, "state_local", 3.9),
        (2002, "other_federal", -2.4),
        # ---------- 2003 ----------
        (2003, "statutory", 35.0),
        (2003, "foreign_ops", -0.4),
        (2003, "state_local", 2.2),
        (2003, "other_federal", -0.2),
    ]

    # Add some noise years (1999-2000, 2004-2005) with random-looking data.
    noise_rows: List[Tuple[int, str, float]] = [
        # 1999
        (1999, "statutory", 35.0),
        (1999, "foreign_ops", 2.1),
        (1999, "state_local", 2.8),
        (1999, "other_federal", -1.0),
        # 2000
        (2000, "statutory", 35.0),
        (2000, "foreign_ops", 1.5),
        (2000, "state_local", 3.1),
        (2000, "other_federal", -0.5),
        # 2004
        (2004, "statutory", 35.0),
        (2004, "foreign_ops", -1.2),
        (2004, "state_local", 2.9),
        (2004, "other_federal", -0.3),
        # 2005
        (2005, "statutory", 35.0),
        (2005, "foreign_ops", 0.8),
        (2005, "state_local", 2.7),
        (2005, "other_federal", -0.4),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO tax_components (year, component, pct_value) VALUES (?, ?, ?);",
        canonical_rows + noise_rows,
    )


def _insert_tax_adjustments(cur: sqlite3.Cursor) -> None:
    dummy_data = [
        (2001, "UK_SUPP", "U.K. supplementary charge enacted", 0.0),
        (2002, "UK_SUPP", "U.K. supplementary charge enacted", 7.0),
        (2003, "ASSET_SALE", "Gain on pipeline asset sale", -0.3),
        (2003, "DEPR_BONUS", "Bonus depreciation phase-out", 0.4),
        (2004, "R&D_CREDIT", "Expiration of R&D tax credit", 0.6),
    ]

    cur.executemany(
        "INSERT INTO tax_adjustments (year, adj_code, description, pct_impact) VALUES (?, ?, ?, ?);",
        dummy_data,
    )


def main(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_tax_components(cur)
    _insert_tax_adjustments(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with richer schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    main(args.output)
